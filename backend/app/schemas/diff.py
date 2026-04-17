import uuid

from pydantic import BaseModel


class DiffRequest(BaseModel):
    doc_v1_id: uuid.UUID
    doc_v2_id: uuid.UUID


class ChangedSection(BaseModel):
    section: str
    change_type: str
    significance: str


class DiffResponse(BaseModel):
    changed_sections: list[ChangedSection]
    critical_changes: bool
    summary: str
    diff_html: str | None = None
