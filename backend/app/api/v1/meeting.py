import uuid

from fastapi import APIRouter, Depends, UploadFile, File, Form, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import AuthContext, get_current_user, require_permission
from app.db.session import get_db_session
from app.services.meeting import MeetingSummarisationService, MeetingType

router = APIRouter(prefix="/meeting", tags=["Meeting"])


@router.post("/summarise-transcript")
async def summarise_transcript(
    transcript: str = Form(None),
    meeting_type: str = Form("regular_review"),
    title: str = Form("Meeting Summary"),
    date: str = Form("Unknown"),
    auth: AuthContext = Depends(require_permission("documents:submit")),
):
    service = MeetingSummarisationService()
    try:
        mtype = MeetingType(meeting_type)
    except ValueError:
        mtype = MeetingType.REGULAR_REVIEW

    summary = service.summarise_meeting(transcript or "", mtype, {"title": title, "date": date})

    return {
        "id": str(summary.id),
        "meeting_type": summary.meeting_type.value,
        "title": summary.title,
        "date": summary.date,
        "participants": summary.participants,
        "key_decisions": [
            {"description": d.description, "context": d.context, "decided_by": d.decided_by}
            for d in summary.key_decisions
        ],
        "action_items": [
            {"description": a.description, "assignee": a.assignee, "deadline": a.deadline, "priority": a.priority}
            for a in summary.action_items
        ],
        "next_steps": summary.next_steps,
        "standardised_summary": summary.standardised_summary,
    }


@router.post("/summarise-audio")
async def summarise_audio(
    file: UploadFile = File(...),
    meeting_type: str = Form("regular_review"),
    title: str = Form("Audio Meeting Summary"),
    date: str = Form("Unknown"),
    auth: AuthContext = Depends(require_permission("documents:submit")),
):
    import tempfile, os
    service = MeetingSummarisationService()

    suffix = os.path.splitext(file.filename or ".wav")[1]
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        transcript_text = service.transcribe_audio(tmp_path)
    finally:
        os.unlink(tmp_path)

    try:
        mtype = MeetingType(meeting_type)
    except ValueError:
        mtype = MeetingType.REGULAR_REVIEW

    summary = service.summarise_meeting(transcript_text, mtype, {"title": title, "date": date})

    return {
        "id": str(summary.id),
        "meeting_type": summary.meeting_type.value,
        "title": summary.title,
        "date": summary.date,
        "participants": summary.participants,
        "key_decisions": [{"description": d.description} for d in summary.key_decisions],
        "action_items": [{"description": a.description, "assignee": a.assignee, "priority": a.priority} for a in summary.action_items],
        "next_steps": summary.next_steps,
        "standardised_summary": summary.standardised_summary,
    }
