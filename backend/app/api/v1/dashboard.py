from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import AuthContext, get_current_user, require_role
from app.db.session import get_db_session
from app.models.models import Document, SeriousAdverseEvent
from app.schemas.dashboard import OfficerSummaryResponse

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/officer-summary", response_model=OfficerSummaryResponse)
async def officer_summary(
    db: AsyncSession = Depends(get_db_session),
    auth: AuthContext = Depends(require_role("CDSCO_OFFICER", "ADMIN")),
):
    pending_result = await db.execute(
        select(func.count()).select_from(Document).where(Document.status == "READY")
    )
    pending_review = pending_result.scalar() or 0

    incomplete_result = await db.execute(
        select(func.count()).select_from(Document).where(Document.completeness_score < 0.7)
    )
    incomplete_docs = incomplete_result.scalar() or 0

    signals_result = await db.execute(
        select(func.count()).select_from(SeriousAdverseEvent).where(SeriousAdverseEvent.signal_detected == True)
    )
    sae_signals = signals_result.scalar() or 0

    avg_result = await db.execute(
        select(func.avg(Document.completeness_score))
    )
    avg_completeness = avg_result.scalar() or 0.0

    flagged_result = await db.execute(
        select(SeriousAdverseEvent).where(SeriousAdverseEvent.requires_review == True).limit(10)
    )
    flagged_saes = [
        {"id": str(sae.id), "drug_name": sae.drug_name, "severity": sae.severity_label}
        for sae in flagged_result.scalars().all()
    ]

    signal_alerts_result = await db.execute(
        select(SeriousAdverseEvent).where(SeriousAdverseEvent.signal_detected == True).limit(10)
    )
    signal_alerts = [
        {"id": str(sae.id), "drug_name": sae.drug_name, "prr": sae.prr_score, "meddra_pt": sae.meddra_pt}
        for sae in signal_alerts_result.scalars().all()
    ]

    recent_result = await db.execute(
        select(Document).order_by(Document.created_at.desc()).limit(5)
    )
    recent_activity = [
        {"id": str(d.id), "submission_id": d.submission_id, "doc_type": d.doc_type, "status": d.status}
        for d in recent_result.scalars().all()
    ]

    return OfficerSummaryResponse(
        pending_review=pending_review,
        incomplete_docs=incomplete_docs,
        sae_signals=sae_signals,
        avg_completeness=float(avg_completeness),
        flagged_saes=flagged_saes,
        signal_alerts=signal_alerts,
        recent_activity=recent_activity,
    )
