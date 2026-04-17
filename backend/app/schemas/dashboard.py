from pydantic import BaseModel


class OfficerSummaryResponse(BaseModel):
    pending_review: int
    incomplete_docs: int
    sae_signals: int
    avg_completeness: float
    flagged_saes: list[dict]
    signal_alerts: list[dict]
    recent_activity: list[dict]
