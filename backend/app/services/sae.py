import hashlib
import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import SeriousAdverseEvent
from app.services.vector_store import QdrantService


@dataclass(frozen=True)
class DuplicateCheckResult:
    is_duplicate: bool
    duplicate_of: uuid.UUID | None
    confidence: float
    candidate_ids: list[uuid.UUID]


class SAEService:
    def __init__(self, db: AsyncSession):
        self._db = db
        self._qdrant = QdrantService()

    async def classify_severity(self, sae_id: uuid.UUID) -> dict:
        sae = await self._db.get(SeriousAdverseEvent, sae_id)
        if sae is None:
            raise ValueError(f"SAE {sae_id} not found")
        return {
            "sae_id": str(sae_id),
            "outcome": sae.outcome,
            "causality": sae.causality,
            "meddra_pt": sae.meddra_pt,
            "meddra_soc": sae.meddra_soc,
            "severity_label": sae.severity_label,
            "severity_confidence": sae.severity_confidence,
        }

    async def check_duplicate(self, sae: SeriousAdverseEvent) -> DuplicateCheckResult:
        exact_hash = self._compute_exact_hash(sae)
        existing = await self._find_exact_match(exact_hash)
        if existing:
            return DuplicateCheckResult(
                is_duplicate=True,
                duplicate_of=existing.id,
                confidence=1.0,
                candidate_ids=[existing.id],
            )

        candidates = await self._fuzzy_search(sae)
        if not candidates:
            return DuplicateCheckResult(
                is_duplicate=False,
                duplicate_of=None,
                confidence=0.0,
                candidate_ids=[],
            )

        best = max(candidates, key=lambda c: c.score)
        threshold_dup = 0.92
        threshold_review = 0.75

        if best.score >= threshold_dup:
            return DuplicateCheckResult(
                is_duplicate=True,
                duplicate_of=uuid.UUID(str(best.chunk_id)),
                confidence=best.score,
                candidate_ids=[uuid.UUID(str(c.chunk_id)) for c in candidates],
            )
        if best.score >= threshold_review:
            return DuplicateCheckResult(
                is_duplicate=False,
                duplicate_of=None,
                confidence=best.score,
                candidate_ids=[uuid.UUID(str(c.chunk_id)) for c in candidates],
            )

        return DuplicateCheckResult(
            is_duplicate=False,
            duplicate_of=None,
            confidence=best.score,
            candidate_ids=[],
        )

    def _compute_exact_hash(self, sae: SeriousAdverseEvent) -> str:
        key = f"{sae.drug_name}:{sae.meddra_pt}:{sae.onset_date}:{sae.reporter_type}"
        return hashlib.sha256(key.encode()).hexdigest()

    async def _find_exact_match(self, hash_key: str) -> SeriousAdverseEvent | None:
        result = await self._db.execute(
            select(SeriousAdverseEvent).limit(100)
        )
        for sae in result.scalars().all():
            if self._compute_exact_hash(sae) == hash_key:
                return sae
        return None

    async def _fuzzy_search(self, sae: SeriousAdverseEvent):
        from app.ml.embedding import EmbeddingEngine
        engine = EmbeddingEngine()
        narrative = f"{sae.drug_name} {sae.meddra_pt or ''} {sae.meddra_soc or ''}"
        vector = engine.embed_single(narrative)
        return self._qdrant.search(
            query_vector=vector,
            limit=20,
            collection_name="sae_embeddings",
        )
