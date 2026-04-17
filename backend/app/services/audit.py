import hashlib

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import AuditEvent
from app.schemas.audit import AuditEventCreate


async def append_audit_event(db: AsyncSession, event: AuditEventCreate) -> AuditEvent:
    prev_result = await db.execute(
        select(AuditEvent.row_hash).order_by(AuditEvent.id.desc()).limit(1)
    )
    prev_hash = prev_result.scalar_one_or_none() or "GENESIS"

    row_data = "|".join([
        event.event_type,
        str(event.actor_id or ""),
        str(event.resource_id or ""),
        str(event.action or ""),
    ])
    row_hash = hashlib.sha256(f"{prev_hash}:{row_data}".encode()).hexdigest()

    record = AuditEvent(
        event_type=event.event_type,
        actor_id=_safe_uuid(event.actor_id),
        resource_type=event.resource_type,
        resource_id=_safe_uuid(event.resource_id),
        action=event.action,
        metadata_=event.metadata,
        prev_hash=prev_hash,
        row_hash=row_hash,
    )
    db.add(record)
    await db.flush()
    return record


def _safe_uuid(value: str | None):
    import uuid
    if value is None:
        return None
    try:
        return uuid.UUID(str(value))
    except (ValueError, AttributeError):
        return None
