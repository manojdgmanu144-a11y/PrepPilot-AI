"""
Health check and system-status routes.
"""
from fastapi import APIRouter
from app.config import get_settings

router = APIRouter(prefix="/health", tags=["health"])
settings = get_settings()


@router.get("", summary="Basic liveness check")
async def health() -> dict:
    return {"status": "ok", "service": "PrepPilot AI Backend"}


@router.get("/config", summary="Configuration status (dev only)")
async def config_status() -> dict:
    """
    Returns safe, non-secret configuration details.
    Useful for verifying that credentials and flags are loaded correctly.
    """
    return {
        "app_env": settings.app_env,
        "ai_mock_mode": settings.ai_mock_mode,
        "watsonx_configured": settings.watsonx_configured,
        "granite_model_id": settings.granite_model_id,
        "embedding_model_id": settings.embedding_model_id,
        "frontend_url": settings.frontend_url,
    }
