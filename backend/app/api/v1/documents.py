import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import AuthContext, get_current_user, require_permission
from app.db.session import get_db_session
from app.models.models import Document
from app.schemas.document import (
    DocumentIngestResponse,
    DocumentListResponse,
    DocumentStatusResponse,
    DocumentSummaryResponse,
)
from app.services.storage import StorageService
from app.tasks.processing import process_document

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/ingest", response_model=DocumentIngestResponse, status_code=status.HTTP_202_ACCEPTED)
async def ingest_document(
    file: UploadFile = File(...),
    doc_type: str = Form(...),
    submission_id: str = Form(...),
    drug_name: str = Form(None),
    db: AsyncSession = Depends(get_db_session),
    auth: AuthContext = Depends(require_permission("documents:submit")),
):
    document = Document(
        submission_id=submission_id,
        doc_type=doc_type,
        drug_name=drug_name,
        sponsor_id=auth.sponsor_id,
        ingested_by=auth.user_id,
        status="PROCESSING",
    )
    db.add(document)
    await db.flush()

    file_data = await file.read()
    storage = StorageService()
    raw_path = storage.upload_raw(file_data, document.id, file.filename or "upload.pdf")
    document.raw_file_path = raw_path

    task = process_document.delay(
        document_id=str(document.id),
        file_path=raw_path,
        doc_type=doc_type,
    )

    return DocumentIngestResponse(
        document_id=document.id,
        task_id=task.id,
        status="QUEUED",
    )


@router.get("/{doc_id}/status", response_model=DocumentStatusResponse)
async def get_document_status(
    doc_id: uuid.UUID,
    db: AsyncSession = Depends(get_db_session),
    auth: AuthContext = Depends(get_current_user),
):
    document = await db.get(Document, doc_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    processing_steps = ["INGESTED"]
    if document.pii_cleared:
        processing_steps.append("PII_CLEARED")
    if document.completeness_score is not None:
        processing_steps.append("COMPLETENESS_CHECKED")
    if document.status == "READY":
        processing_steps.append("INDEXED")

    return DocumentStatusResponse(
        id=document.id,
        submission_id=document.submission_id,
        doc_type=document.doc_type,
        drug_name=document.drug_name,
        status=document.status,
        completeness_score=document.completeness_score,
        pii_cleared=document.pii_cleared,
        version_no=document.version_no,
        created_at=document.created_at,
        processing_steps=processing_steps,
    )


@router.get("/{doc_id}/summary", response_model=DocumentSummaryResponse)
async def get_document_summary(
    doc_id: uuid.UUID,
    db: AsyncSession = Depends(get_db_session),
    auth: AuthContext = Depends(require_permission("documents:read")),
):
    document = await db.get(Document, doc_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    from app.services.rag import RAGService
    rag = RAGService()
    result = rag.query(f"Summarize document {doc_id}", doc_ids=[doc_id])

    from app.models.models import SeriousAdverseEvent
    sae_count_result = await db.execute(
        select(func.count()).select_from(SeriousAdverseEvent).where(SeriousAdverseEvent.document_id == doc_id)
    )
    sae_count = sae_count_result.scalar() or 0

    return DocumentSummaryResponse(
        document_id=doc_id,
        summary=result.answer,
        key_findings=[],
        missing_fields=[],
        sae_count=sae_count,
    )


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    page: int = 1,
    page_size: int = 20,
    doc_type: str | None = None,
    status: str | None = None,
    db: AsyncSession = Depends(get_db_session),
    auth: AuthContext = Depends(get_current_user),
):
    query = select(Document)
    count_query = select(func.count()).select_from(Document)

    if doc_type:
        query = query.where(Document.doc_type == doc_type)
        count_query = count_query.where(Document.doc_type == doc_type)
    if status:
        query = query.where(Document.status == status)
        count_query = count_query.where(Document.status == status)

    if auth.sponsor_id:
        query = query.where(Document.sponsor_id == auth.sponsor_id)
        count_query = count_query.where(Document.sponsor_id == auth.sponsor_id)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    offset = (page - 1) * page_size
    query = query.order_by(Document.created_at.desc()).offset(offset).limit(page_size)
    result = await db.execute(query)
    documents = list(result.scalars().all())

    return DocumentListResponse(
        documents=[
            DocumentStatusResponse(
                id=d.id,
                submission_id=d.submission_id,
                doc_type=d.doc_type,
                drug_name=d.drug_name,
                status=d.status,
                completeness_score=d.completeness_score,
                pii_cleared=d.pii_cleared,
                version_no=d.version_no,
                created_at=d.created_at,
                processing_steps=[],
            )
            for d in documents
        ],
        total=total,
        page=page,
        page_size=page_size,
    )
