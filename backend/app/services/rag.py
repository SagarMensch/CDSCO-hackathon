import uuid
from dataclasses import dataclass

from app.core.config import get_settings
from app.ml.embedding import EmbeddingEngine
from app.ml.reranker import RerankerEngine
from app.ml.llm import LLSEngine
from app.services.vector_store import QdrantService
from app.schemas.query import QueryResponse, QuerySource


@dataclass(frozen=True)
class RetrievalCandidate:
    chunk_id: uuid.UUID
    doc_id: uuid.UUID
    content: str
    score: float
    section_title: str | None
    page_no: int | None
    source: str


class RAGService:
    def __init__(self):
        self._settings = get_settings()
        self._embedding_engine = EmbeddingEngine()
        self._reranker = RerankerEngine()
        self._llm = LLSEngine()
        self._qdrant = QdrantService()
        self._bm25 = None

    def _ensure_bm25(self):
        if self._bm25 is None:
            import bm25s
            self._bm25 = bm25s

    def query(self, question: str, doc_ids: list[uuid.UUID] | None = None, filters: dict | None = None) -> QueryResponse:
        query_vector = self._embedding_engine.embed_single(question)
        dense_results = self._dense_retrieve(query_vector, doc_ids)
        sparse_results = self._sparse_retrieve(question)
        structured_results = self._structured_retrieve(question, filters)

        fused = self._reciprocal_rank_fusion(dense_results, sparse_results, structured_results)
        reranked = self._rerank(question, fused)
        final_chunks = reranked[: self._settings.RAG_FINAL_CHUNKS]
        context_texts = [c.content for c in final_chunks]

        llm_result = self._llm.answer_with_citations(question, context_texts)

        sources = [
            QuerySource(
                chunk_id=c.chunk_id,
                page_no=c.page_no,
                section_title=c.section_title,
                content_snippet=c.content[:300],
                score=c.score,
            )
            for c in final_chunks
        ]

        return QueryResponse(
            answer=llm_result.get("answer", ""),
            sources=sources,
            confidence=llm_result.get("confidence", 0.0),
            requires_review=llm_result.get("requires_review", True),
        )

    def _dense_retrieve(self, query_vector: list[float], doc_ids: list[uuid.UUID] | None = None) -> list[RetrievalCandidate]:
        from qdrant_client.models import Filter, MatchValue
        qdrant_filter = None
        if doc_ids:
            qdrant_filter = Filter(must=[MatchValue(key="doc_id", value=str(d)) for d in doc_ids[:1]])

        results = self._qdrant.search(
            query_vector=query_vector,
            limit=self._settings.RAG_TOP_K_DENSE,
            filters=qdrant_filter,
        )
        return [
            RetrievalCandidate(
                chunk_id=r.chunk_id,
                doc_id=r.doc_id,
                content=r.content,
                score=r.score,
                section_title=r.section_title,
                page_no=r.page_no,
                source="dense",
            )
            for r in results
        ]

    def _sparse_retrieve(self, query: str) -> list[RetrievalCandidate]:
        return []

    def _structured_retrieve(self, query: str, filters: dict | None = None) -> list[RetrievalCandidate]:
        return []

    def _reciprocal_rank_fusion(
        self,
        dense: list[RetrievalCandidate],
        sparse: list[RetrievalCandidate],
        structured: list[RetrievalCandidate],
    ) -> list[RetrievalCandidate]:
        k = self._settings.RRF_K
        scores: dict[uuid.UUID, float] = {}
        candidates: dict[uuid.UUID, RetrievalCandidate] = {}

        for rank, candidate in enumerate(dense):
            scores[candidate.chunk_id] = scores.get(candidate.chunk_id, 0.0) + 1.0 / (k + rank + 1)
            candidates[candidate.chunk_id] = candidate

        for rank, candidate in enumerate(sparse):
            scores[candidate.chunk_id] = scores.get(candidate.chunk_id, 0.0) + 1.0 / (k + rank + 1)
            candidates[candidate.chunk_id] = candidate

        for rank, candidate in enumerate(structured):
            scores[candidate.chunk_id] = scores.get(candidate.chunk_id, 0.0) + 1.0 / (k + rank + 1)
            candidates[candidate.chunk_id] = candidate

        sorted_ids = sorted(scores.keys(), key=lambda cid: scores[cid], reverse=True)
        return [candidates[cid] for cid in sorted_ids[:50]]

    def _rerank(self, query: str, candidates: list[RetrievalCandidate]) -> list[RetrievalCandidate]:
        if not candidates:
            return candidates
        documents = [c.content for c in candidates]
        ranked_indices = self._reranker.rerank(query, documents, top_k=min(len(candidates), 15))
        return [candidates[idx] for idx, _ in ranked_indices]
