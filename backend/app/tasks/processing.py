import uuid
import logging

from celery import shared_task

from app.core.config import get_settings

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def process_document(self, document_id: str, file_path: str, doc_type: str) -> dict:
    logger.info("Processing document %s of type %s", document_id, doc_type)

    from app.services.ingestion import IngestionService
    from app.services.chunking import ChunkingService
    from app.services.pii_detection import PIIDetectionService
    from app.services.anonymisation import AnonymisationService
    from app.ml.embedding import EmbeddingEngine
    from app.services.vector_store import QdrantService

    try:
        ingestion = IngestionService()
        extraction = ingestion.extract_pdf(file_path)

        all_text = ""
        for page in extraction["pages"]:
            all_text += page["text"] + "\n"

        pii_service = PIIDetectionService()
        detections = pii_service.detect_all(all_text)

        anon_service = AnonymisationService()
        anonymised_text, _ = anon_service.anonymise(all_text, detections)

        chunker = ChunkingService()
        chunks = chunker.chunk_document(anonymised_text)

        embedder = EmbeddingEngine()
        texts = [c.content for c in chunks]
        vectors = embedder.embed_batch(texts)

        qdrant = QdrantService()
        from qdrant_client.models import PointStruct

        points = []
        for chunk, vector in zip(chunks, vectors):
            point = PointStruct(
                id=str(chunk.chunk_id),
                vector=vector,
                payload={
                    "doc_id": document_id,
                    "doc_type": doc_type,
                    "chunk_index": chunk.chunk_index,
                    "section_title": chunk.section_title,
                    "page_no": chunk.page_no,
                    "content": chunk.content,
                    "has_table": chunk.has_table,
                    "has_figure": chunk.has_figure,
                    "anonymised": True,
                },
            )
            points.append(point)

        qdrant.upsert_chunks(points)

        logger.info("Document %s processed: %d chunks indexed", document_id, len(chunks))
        return {"document_id": document_id, "status": "READY", "chunk_count": len(chunks)}

    except Exception as exc:
        logger.error("Failed to process document %s: %s", document_id, exc)
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def process_sae(self, sae_id: str, narrative: str, structured_fields: dict) -> dict:
    logger.info("Processing SAE %s", sae_id)

    from app.ml.llm import LLSEngine
    from app.ml.embedding import EmbeddingEngine
    from app.services.vector_store import QdrantService
    from qdrant_client.models import PointStruct

    try:
        llm = LLSEngine()
        classification = llm.classify_sae(narrative)

        embedder = EmbeddingEngine()
        vector = embedder.embed_single(f"{narrative} {' '.join(str(v) for v in structured_fields.values())}")

        qdrant = QdrantService()
        point = PointStruct(
            id=sae_id,
            vector=vector,
            payload={
                "sae_id": sae_id,
                "drug_name": structured_fields.get("drug_name", ""),
                "meddra_pt": classification.get("meddra_pt"),
                "outcome": classification.get("outcome"),
                "narrative_snippet": narrative[:500],
            },
        )
        qdrant.upsert_chunks([point], collection_name=get_settings().QDRANT_COLLECTION_SAE)

        logger.info("SAE %s classified: %s", sae_id, classification.get("severity_label"))
        return {"sae_id": sae_id, "classification": classification}

    except Exception as exc:
        logger.error("Failed to process SAE %s: %s", sae_id, exc)
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=2)
def generate_embeddings(self, chunk_ids: list[str]) -> dict:
    logger.info("Generating embeddings for %d chunks", len(chunk_ids))

    from app.ml.embedding import EmbeddingEngine

    try:
        embedder = EmbeddingEngine()
        embedder.embed_batch(chunk_ids)
        return {"chunk_count": len(chunk_ids), "status": "COMPLETE"}
    except Exception as exc:
        logger.error("Embedding generation failed: %s", exc)
        raise self.retry(exc=exc)
