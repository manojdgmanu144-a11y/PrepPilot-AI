"""
Roadmap API endpoints.

GET  /roadmap              — retrieve current roadmap
POST /roadmap/generate     — generate (or regenerate) roadmap using Granite + skill gap analysis
PATCH /roadmap/{item_id}/progress — update an item's status
"""
from fastapi import APIRouter, HTTPException, Query, status
from app.dependencies import DBSession
from app.services import roadmap_service
from app.schemas.roadmap_schemas import (
    RoadmapResponse,
    UpdateProgressRequest,
    UpdateProgressResponse,
)

router = APIRouter(prefix="/roadmap", tags=["roadmap"])


@router.get("", response_model=RoadmapResponse)
async def get_roadmap(
    db: DBSession,
    user_id: int = Query(..., ge=1, description="Candidate profile ID"),
):
    """Return the saved learning roadmap for a candidate."""
    return await roadmap_service.get_roadmap(db, user_id)


@router.post("/generate", response_model=RoadmapResponse, status_code=status.HTTP_201_CREATED)
async def generate_roadmap(
    db: DBSession,
    user_id: int = Query(..., ge=1),
):
    """
    Generate (or regenerate) a personalised learning roadmap.
    Uses IBM Granite in production; uses mock templates in AI_MOCK_MODE=true.
    Clears and replaces any existing roadmap for this user.
    """
    try:
        result = await roadmap_service.generate_roadmap(db, user_id)
        await db.commit()
        return result
    except HTTPException:
        raise
    except Exception as exc:
        from app.core.granite_client import GraniteError
        exc_name = type(exc).__name__
        if isinstance(exc, GraniteError):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Roadmap generation failed (IBM Granite error): {exc}",
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Roadmap generation failed: {exc_name}: {exc}",
        )


@router.patch("/{item_id}/progress", response_model=UpdateProgressResponse)
async def update_progress(
    item_id: int,
    body: UpdateProgressRequest,
    db: DBSession,
):
    """Update the progress status of a single roadmap item."""
    result = await roadmap_service.update_roadmap_item(db, item_id, body.status)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Roadmap item {item_id} not found.",
        )
    await db.commit()
    return result
