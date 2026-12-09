"""
Analytics API endpoints.
All statistics are computed from real DB records — nothing is hardcoded.
"""
from fastapi import APIRouter, Query
from app.dependencies import DBSession
from app.services import analytics_service
from app.schemas.analytics_schemas import (
    DashboardStats,
    PerformanceData,
    SkillGapData,
    InterviewHistory,
)

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/dashboard", response_model=DashboardStats)
async def get_dashboard(
    db: DBSession,
    user_id: int = Query(..., ge=1, description="Candidate profile ID"),
):
    """Return summary statistics for the candidate dashboard."""
    return await analytics_service.get_dashboard_stats(db, user_id)


@router.get("/performance", response_model=PerformanceData)
async def get_performance(
    db: DBSession,
    user_id: int = Query(..., ge=1),
):
    """Return detailed performance data: scores over time, by category, difficulty, topic."""
    return await analytics_service.get_performance_data(db, user_id)


@router.get("/skill-gaps", response_model=SkillGapData)
async def get_skill_gaps_endpoint(
    db: DBSession,
    user_id: int = Query(..., ge=1),
):
    """Analyse evaluation data to identify skill gaps and weak topics."""
    return await analytics_service.get_skill_gaps(db, user_id)


@router.get("/history", response_model=InterviewHistory)
async def get_history(
    db: DBSession,
    user_id: int = Query(..., ge=1),
):
    """Return full interview session history for the candidate."""
    return await analytics_service.get_interview_history(db, user_id)
