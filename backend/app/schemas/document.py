import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class DocumentIngestRequest(BaseModel):
    doc_type: str = Field(..., pattern="^(NDA|CTA|SAE|PSUR|BA_BE|AMENDMENT)$")
    submission_id: str = Field(..., min_length=1, max_length=64)
    drug_name: str | None = None


class DocumentIngestResponse(BaseModel):
    document_id: uuid.UUID
    task_id: str
    status: str = "QUEUED"


class DocumentStatusResponse(BaseModel):
    id: uuid.UUID
    submission_id: str
    doc_type: str
    drug_name: str | None
    status: str
    completeness_score: float | None
    pii_cleared: bool
    version_no: int
    created_at: datetime
    processing_steps: list[str] = []

    model_config = {"from_attributes": True}


class DocumentSummaryResponse(BaseModel):
    document_id: uuid.UUID
    summary: str
    key_findings: list[str]
    missing_fields: list[str]
    sae_count: int


class DocumentListResponse(BaseModel):
    documents: list[DocumentStatusResponse]
    total: int
    page: int
    page_size: int
