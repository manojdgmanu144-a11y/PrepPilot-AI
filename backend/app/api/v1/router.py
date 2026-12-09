"""
v1 API root router — mounts all sub-routers.
"""
from fastapi import APIRouter
from app.api.v1.health import router as health_router
from app.api.v1.profiles import router as profiles_router
from app.api.v1.resume import router as resume_router
from app.api.v1.ai import router as ai_router
from app.api.v1.knowledge import router as knowledge_router
from app.api.v1.rag import router as rag_router
from app.api.v1.interviews import router as interviews_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.roadmap import router as roadmap_router

router = APIRouter(prefix="/api/v1")

router.include_router(health_router)
router.include_router(profiles_router)
router.include_router(resume_router)
router.include_router(ai_router)
router.include_router(knowledge_router)
router.include_router(rag_router)
router.include_router(interviews_router)
router.include_router(analytics_router)
router.include_router(roadmap_router)
