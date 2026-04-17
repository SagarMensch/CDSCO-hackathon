import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import AuthContext, require_permission
from app.db.session import get_db_session
from app.models.models import Document
from app.schemas.diff import DiffRequest, DiffResponse
from app.services.diffing import DiffService

router = APIRouter(prefix="/diff", tags=["Diff"])


@router.post("", response_model=DiffResponse)
async def compute_diff(
    payload: DiffRequest,
    db: AsyncSession = Depends(get_db_session),
    auth: AuthContext = Depends(require_permission("diff:read")),
):
    doc_v1 = await db.get(Document, payload.doc_v1_id)
    doc_v2 = await db.get(Document, payload.doc_v2_id)

    if doc_v1 is None or doc_v2 is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or both documents not found",
        )

    service = DiffService(db)
    return await service.compute_diff(payload.doc_v1_id, payload.doc_v2_id)
