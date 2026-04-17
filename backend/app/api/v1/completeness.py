import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import AuthContext, get_current_user, require_permission
from app.db.session import get_db_session
from app.models.models import CompletenessReport, Document, User
from app.schemas.completeness import CompletenessCheckResponse, CompletenessReviewRequest, CompletenessReviewResponse
from app.services.completeness import CompletenessService
from app.services.audit import append_audit_event
from app.schemas.audit import AuditEventCreate

router = APIRouter(prefix="/completeness", tags=["Completeness"])


@router.post("/{doc_id}/check", response_model=CompletenessCheckResponse)
async def check_completeness(
    doc_id: uuid.UUID,
    db: AsyncSession = Depends(get_db_session),
    auth: AuthContext = Depends(require_permission("completeness:check")),
):
    document = await db.get(Document, doc_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    service = CompletenessService(db)
    return await service.check(doc_id)


@router.post("/{doc_id}/decision", response_model=CompletenessReviewResponse)
async def review_decision(
    doc_id: uuid.UUID,
    payload: CompletenessReviewRequest,
    db: AsyncSession = Depends(get_db_session),
    auth: AuthContext = Depends(require_permission("documents:review")),
):
    document = await db.get(Document, doc_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    latest_report = await db.execute(
        __import__("sqlalchemy").select(CompletenessReport)
        .where(CompletenessReport.document_id == doc_id)
        .order_by(CompletenessReport.generated_at.desc())
        .limit(1)
    )
    report = latest_report.scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No completeness report found")

    report.reviewed_by = auth.user_id
    report.review_decision = payload.decision
    report.review_notes = payload.notes
    document.status = "REVIEWED"

    audit_event = await append_audit_event(db, __import__("app.schemas.audit", fromlist=["AuditEventCreate"]).AuditEventCreate(
        event_type="REVIEW_DECISION",
        actor_id=str(auth.user_id),
        resource_type="document",
        resource_id=str(doc_id),
        action=payload.decision,
        metadata={"decision": payload.decision, "notes": payload.notes},
    ))

    return CompletenessReviewResponse(
        decision_id=report.id,
        audit_ref=str(audit_event.row_hash),
    )
