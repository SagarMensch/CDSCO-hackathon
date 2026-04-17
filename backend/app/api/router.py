from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.completeness import router as completeness_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.diff import router as diff_router
from app.api.v1.documents import router as documents_router
from app.api.v1.evaluation import router as evaluation_router
from app.api.v1.inspection import router as inspection_router
from app.api.v1.meeting import router as meeting_router
from app.api.v1.query import router as query_router
from app.api.v1.sae import router as sae_router

v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(auth_router)
v1_router.include_router(documents_router)
v1_router.include_router(sae_router)
v1_router.include_router(query_router)
v1_router.include_router(completeness_router)
v1_router.include_router(diff_router)
v1_router.include_router(dashboard_router)
v1_router.include_router(inspection_router)
v1_router.include_router(meeting_router)
v1_router.include_router(evaluation_router)
