import uuid

from pydantic import BaseModel


class QueryRequest(BaseModel):
    question: str
    doc_ids: list[uuid.UUID] | None = None
    filters: dict | None = None


class QuerySource(BaseModel):
    chunk_id: uuid.UUID
    page_no: int | None
    section_title: str | None
    content_snippet: str
    score: float


class QueryResponse(BaseModel):
    answer: str
    sources: list[QuerySource]
    confidence: float
    requires_review: bool


class QueryStreamEvent(BaseModel):
    type: str
    data: str
