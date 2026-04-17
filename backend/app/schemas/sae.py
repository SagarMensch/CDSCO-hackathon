import uuid
from datetime import datetime

from pydantic import BaseModel


class SAESubmitRequest(BaseModel):
    narrative: str
    structured_fields: dict


class SAESubmitResponse(BaseModel):
    sae_id: uuid.UUID
    severity_label: str | None
    duplicate_check: dict


class SAEClassificationResponse(BaseModel):
    id: uuid.UUID
    outcome: str | None
    causality: str | None
    meddra_pt: str | None
    meddra_soc: str | None
    severity_label: str | None
    severity_confidence: float | None
    evidence_spans: list[str]
    prr_score: float | None
    signal_detected: bool

    model_config = {"from_attributes": True}


class SAEListResponse(BaseModel):
    events: list[SAEClassificationResponse]
    total: int
    page: int
    page_size: int
