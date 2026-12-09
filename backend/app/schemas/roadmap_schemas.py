"""
Pydantic schemas for roadmap endpoints.
"""
from __future__ import annotations
from pydantic import BaseModel, Field


# ── Roadmap item ──────────────────────────────────────────────────────────────

class RoadmapItemOut(BaseModel):
    id: int
    user_id: int
    topic: str
    description: str | None
    priority: str
    status: str
    source: str | None
    learning_objectives: list[str]
    practice_questions: list[str]
    order_index: int
    created_at: str
    updated_at: str

    model_config = {"from_attributes": True}


# ── Roadmap response ──────────────────────────────────────────────────────────

class RoadmapResponse(BaseModel):
    items: list[RoadmapItemOut]
    total_count: int
    completed_count: int
    mock_mode: bool
    mock_disclaimer: str | None = None


# ── Progress update ───────────────────────────────────────────────────────────

class UpdateProgressRequest(BaseModel):
    status: str = Field(..., pattern="^(pending|in_progress|completed)$")


class UpdateProgressResponse(BaseModel):
    id: int
    status: str
    updated_at: str
