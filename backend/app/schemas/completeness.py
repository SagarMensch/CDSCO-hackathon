import uuid
from datetime import datetime

from pydantic import BaseModel


class CompletenessCheckResponse(BaseModel):
    document_id: uuid.UUID
    score: float
    missing: list[dict]
    flagged: list[dict]
    recommendation: str
    generated_at: datetime


class CompletenessReviewRequest(BaseModel):
    decision: str
    notes: str | None = None


class CompletenessReviewResponse(BaseModel):
    decision_id: uuid.UUID
    audit_ref: str
