import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import AuthContext, get_current_user, require_permission
from app.db.session import get_db_session
from app.models.models import SeriousAdverseEvent
from app.schemas.sae import SAEClassificationResponse, SAEListResponse, SAESubmitRequest, SAESubmitResponse
from app.services.sae import SAEService
from app.services.audit import append_audit_event
from app.schemas.audit import AuditEventCreate
from app.tasks.processing import process_sae

router = APIRouter(prefix="/sae", tags=["SAE"])


@router.post("/submit", response_model=SAESubmitResponse, status_code=status.HTTP_202_ACCEPTED)
async def submit_sae(
    payload: SAESubmitRequest,
    db: AsyncSession = Depends(get_db_session),
    auth: AuthContext = Depends(require_permission("sae:submit")),
):
    sae = SeriousAdverseEvent(
        drug_name=payload.structured_fields.get("drug_name", "UNKNOWN"),
        atc_code=payload.structured_fields.get("atc_code"),
        reporter_type=payload.structured_fields.get("reporter_type"),
        outcome=payload.structured_fields.get("outcome"),
        onset_date=payload.structured_fields.get("onset_date"),
        report_date=payload.structured_fields.get("report_date"),
    )
    db.add(sae)
    await db.flush()

    task = process_sae.delay(
        sae_id=str(sae.id),
        narrative=payload.narrative,
        structured_fields=payload.structured_fields,
    )

    await append_audit_event(db, AuditEventCreate(
        event_type="SAE_SUBMITTED",
        actor_id=str(auth.user_id),
        resource_type="sae",
        resource_id=str(sae.id),
        action="SUBMIT",
        metadata={"task_id": task.id},
    ))

    return SAESubmitResponse(
        sae_id=sae.id,
        severity_label=None,
        duplicate_check={"task_id": task.id, "status": "QUEUED"},
    )


@router.get("/{sae_id}/classification", response_model=SAEClassificationResponse)
async def get_sae_classification(
    sae_id: uuid.UUID,
    db: AsyncSession = Depends(get_db_session),
    auth: AuthContext = Depends(require_permission("sae:read")),
):
    sae = await db.get(SeriousAdverseEvent, sae_id)
    if sae is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="SAE not found")

    return SAEClassificationResponse(
        id=sae.id,
        outcome=sae.outcome,
        causality=sae.causality,
        meddra_pt=sae.meddra_pt,
        meddra_soc=sae.meddra_soc,
        severity_label=sae.severity_label,
        severity_confidence=sae.severity_confidence,
        evidence_spans=[],
        prr_score=sae.prr_score,
        signal_detected=sae.signal_detected,
    )


@router.get("", response_model=SAEListResponse)
async def list_saes(
    page: int = 1,
    page_size: int = 20,
    drug_name: str | None = None,
    db: AsyncSession = Depends(get_db_session),
    auth: AuthContext = Depends(get_current_user),
):
    query = select(SeriousAdverseEvent)
    count_query = select(func.count()).select_from(SeriousAdverseEvent)

    if drug_name:
        query = query.where(SeriousAdverseEvent.drug_name == drug_name)
        count_query = count_query.where(SeriousAdverseEvent.drug_name == drug_name)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    offset = (page - 1) * page_size
    query = query.order_by(SeriousAdverseEvent.id.desc()).offset(offset).limit(page_size)
    result = await db.execute(query)
    events = list(result.scalars().all())

    return SAEListResponse(
        events=[
            SAEClassificationResponse(
                id=e.id,
                outcome=e.outcome,
                causality=e.causality,
                meddra_pt=e.meddra_pt,
                meddra_soc=e.meddra_soc,
                severity_label=e.severity_label,
                severity_confidence=e.severity_confidence,
                evidence_spans=[],
                prr_score=e.prr_score,
                signal_detected=e.signal_detected,
            )
            for e in events
        ],
        total=total,
        page=page,
        page_size=page_size,
    )
