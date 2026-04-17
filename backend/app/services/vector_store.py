import uuid
from dataclasses import dataclass

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    Filter,
    MatchValue,
    PayloadSchemaType,
    PointStruct,
    VectorParams,
)

from app.core.config import get_settings


@dataclass(frozen=True)
class SearchResult:
    chunk_id: uuid.UUID
    doc_id: uuid.UUID
    score: float
    content: str
    section_title: str | None
    page_no: int | None
    metadata: dict


class QdrantService:
    def __init__(self):
        self._settings = get_settings()
        self._client: QdrantClient | None = None

    @property
    def client(self) -> QdrantClient:
        if self._client is None:
            if self._settings.QDRANT_MODE == "embedded":
                self._client = QdrantClient(path=self._settings.QDRANT_STORAGE_PATH)
            else:
                self._client = QdrantClient(
                    host=self._settings.QDRANT_HOST,
                    port=self._settings.QDRANT_PORT,
                    api_key=self._settings.QDRANT_API_KEY or None,
                )
        return self._client

    def ensure_collections(self) -> None:
        self._ensure_docs_collection()
        self._ensure_sae_collection()

    def _ensure_docs_collection(self) -> None:
        collection_name = self._settings.QDRANT_COLLECTION_DOCS
        existing = [c.name for c in self.client.get_collections().collections]
        if collection_name not in existing:
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=self._settings.EMBEDDING_DIMENSION,
                    distance=Distance.COSINE,
                ),
                hnsw_config={
                    "m": self._settings.HNSW_M,
                    "ef_construct": self._settings.HNSW_EF_CONSTRUCT,
                },
            )
            self.client.create_payload_index(
                collection_name=collection_name,
                field_name="doc_type",
                field_schema=PayloadSchemaType.KEYWORD,
            )
            self.client.create_payload_index(
                collection_name=collection_name,
                field_name="drug_name",
                field_schema=PayloadSchemaType.KEYWORD,
            )

    def _ensure_sae_collection(self) -> None:
        collection_name = self._settings.QDRANT_COLLECTION_SAE
        existing = [c.name for c in self.client.get_collections().collections]
        if collection_name not in existing:
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=self._settings.EMBEDDING_DIMENSION,
                    distance=Distance.COSINE,
                ),
            )

    def upsert_chunks(
        self,
        points: list[PointStruct],
        collection_name: str | None = None,
    ) -> None:
        collection = collection_name or self._settings.QDRANT_COLLECTION_DOCS
        self.client.upsert(collection_name=collection, points=points)

    def search(
        self,
        query_vector: list[float],
        limit: int = 20,
        filters: Filter | None = None,
        collection_name: str | None = None,
    ) -> list[SearchResult]:
        collection = collection_name or self._settings.QDRANT_COLLECTION_DOCS
        results = self.client.search(
            collection_name=collection,
            query_vector=query_vector,
            limit=limit,
            query_filter=filters,
            search_params={"hnsw_ef": self._settings.HNSW_EF_SEARCH},
        )
        return [
            SearchResult(
                chunk_id=uuid.UUID(str(r.id)),
                doc_id=r.payload.get("doc_id"),
                score=r.score,
                content=r.payload.get("content", ""),
                section_title=r.payload.get("section_title"),
                page_no=r.payload.get("page_no"),
                metadata=r.payload or {},
            )
            for r in results
        ]

    def search_by_drug(self, query_vector: list[float], drug_name: str, limit: int = 20) -> list[SearchResult]:
        filters = Filter(must=[MatchValue(key="drug_name", value=drug_name)])
        return self.search(query_vector=query_vector, limit=limit, filters=filters)
