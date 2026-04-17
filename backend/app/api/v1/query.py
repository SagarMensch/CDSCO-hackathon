import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import AuthContext, get_current_user, require_permission
from app.db.session import get_db_session
from app.schemas.query import QueryRequest, QueryResponse, QueryStreamEvent
from app.services.rag import RAGService

router = APIRouter(prefix="/query", tags=["Query"])


@router.post("", response_model=QueryResponse)
async def query_rag(
    payload: QueryRequest,
    auth: AuthContext = Depends(require_permission("query:ask")),
):
    rag = RAGService()
    result = rag.query(
        question=payload.question,
        doc_ids=payload.doc_ids,
        filters=payload.filters,
    )
    return result


@router.get("/stream")
async def stream_query(
    question: str = Query(..., min_length=1),
    auth: AuthContext = Depends(require_permission("query:ask")),
):
    async def event_generator():
        rag = RAGService()

        yield f"data: {QueryStreamEvent(type='source', data='searching').model_dump_json()}\n\n"

        try:
            result = rag.query(question=question)
            yield f"data: {QueryStreamEvent(type='source', data=json.dumps([s.model_dump() for s in result.sources])).model_dump_json()}\n\n"

            words = result.answer.split()
            for word in words:
                yield f"data: {QueryStreamEvent(type='token', data=word).model_dump_json()}\n\n"

            yield f"data: {QueryStreamEvent(type='done', data=json.dumps({'confidence': result.confidence, 'requires_review': result.requires_review})).model_dump_json()}\n\n"
        except Exception as e:
            yield f"data: {QueryStreamEvent(type='error', data=str(e)).model_dump_json()}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
