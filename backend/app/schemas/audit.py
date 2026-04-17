from pydantic import BaseModel


class AuditEventCreate(BaseModel):
    event_type: str
    actor_id: str | None = None
    resource_type: str | None = None
    resource_id: str | None = None
    action: str | None = None
    metadata: dict | None = None


class AuditEventRead(BaseModel):
    id: int
    event_type: str
    actor_id: str | None
    resource_type: str | None
    resource_id: str | None
    action: str | None
    metadata: dict | None
    event_time: str
    row_hash: str | None

    model_config = {"from_attributes": True}
