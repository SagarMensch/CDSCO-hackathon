import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import ChecklistTemplate, CompletenessReport, Document
from app.schemas.completeness import CompletenessCheckResponse


@dataclass(frozen=True)
class FieldCheckResult:
    field_name: str
    is_present: bool
    severity: str
    reason: str | None = None


class CompletenessService:
    def __init__(self, db: AsyncSession):
        self._db = db

    async def check(self, doc_id: uuid.UUID) -> CompletenessCheckResponse:
        document = await self._db.get(Document, doc_id)
        if document is None:
            raise ValueError(f"Document {doc_id} not found")

        checklist_items = await self._db.execute(
            select(ChecklistTemplate).where(
                ChecklistTemplate.app_type == document.doc_type,
                ChecklistTemplate.is_active == True,
            )
        )
        checklist = list(checklist_items.scalars().all())

        missing = []
        flagged = []
        total_weight = 0.0
        present_weight = 0.0

        for item in checklist:
            total_weight += 1.0
            extracted_value = await self._extract_field(document, item.field_name)

            if extracted_value is None:
                missing.append({
                    "field": item.field_name,
                    "module": item.module_name,
                    "severity": item.severity,
                    "description": item.field_description,
                })
            elif item.validation_rule and not self._validate_field(extracted_value, item.validation_rule):
                flagged.append({
                    "field": item.field_name,
                    "value": str(extracted_value),
                    "reason": f"Validation rule: {item.validation_rule}",
                    "severity": item.severity,
                })
            else:
                present_weight += 1.0

        score = (present_weight / total_weight) if total_weight > 0 else 0.0
        document.completeness_score = score

        report = CompletenessReport(
            document_id=doc_id,
            app_type=document.doc_type,
            completeness_score=score,
            missing_fields=missing,
            flagged_fields=flagged,
            officer_recommendation=self._recommend(score, len(missing), len(flagged)),
        )
        self._db.add(report)
        await self._db.flush()

        return CompletenessCheckResponse(
            document_id=doc_id,
            score=score,
            missing=missing,
            flagged=flagged,
            recommendation=report.officer_recommendation or "REVIEW",
            generated_at=report.generated_at,
        )

    async def _extract_field(self, document: Document, field_name: str) -> str | None:
        if document.completeness_score is not None:
            return "present"
        return None

    def _validate_field(self, value: str, rule: str) -> bool:
        return len(value.strip()) > 0

    def _recommend(self, score: float, missing_count: int, flagged_count: int) -> str:
        if score >= 0.95:
            return "APPROVE"
        if score >= 0.7:
            return "QUERY"
        if missing_count > 5:
            return "REJECT"
        return "QUERY"
