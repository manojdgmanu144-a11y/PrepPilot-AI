"""
Pydantic schemas for analytics endpoints.
"""
from __future__ import annotations
from pydantic import BaseModel


# ── Stat cards ────────────────────────────────────────────────────────────────

class DashboardStats(BaseModel):
    total_sessions: int
    completed_sessions: int
    total_questions_answered: int
    average_score: float | None
    best_score: float | None
    category_breakdown: dict[str, int]      # question_type → count
    recent_sessions: list[RecentSession]


class RecentSession(BaseModel):
    session_id: int
    target_role: str
    experience_level: str
    question_type: str
    difficulty: str
    total_questions: int
    answered_questions: int
    average_score: float | None
    status: str
    created_at: str


# ── Performance over time ─────────────────────────────────────────────────────

class ScorePoint(BaseModel):
    session_id: int
    date: str           # ISO date string
    average_score: float
    target_role: str


class CategoryPerformance(BaseModel):
    category: str
    avg_score: float
    count: int


class DifficultyPerformance(BaseModel):
    difficulty: str
    avg_score: float
    count: int


class TopicPerformance(BaseModel):
    topic: str
    avg_score: float
    count: int


class PerformanceData(BaseModel):
    scores_over_time: list[ScorePoint]
    category_performance: list[CategoryPerformance]
    difficulty_performance: list[DifficultyPerformance]
    topic_performance: list[TopicPerformance]


# ── Skill gaps ────────────────────────────────────────────────────────────────

class SkillGapData(BaseModel):
    strong_skills: list[str]
    weak_skills: list[str]
    missing_concepts: list[str]
    weak_topics: list[WeakTopic]
    profile_skills: list[str]
    target_role: str | None


class WeakTopic(BaseModel):
    topic: str
    avg_score: float
    frequency: int


# ── History ───────────────────────────────────────────────────────────────────

class HistoryItem(BaseModel):
    session_id: int
    target_role: str
    experience_level: str
    question_type: str
    difficulty: str
    total_questions: int
    answered_questions: int
    average_score: float | None
    status: str
    created_at: str


class InterviewHistory(BaseModel):
    sessions: list[HistoryItem]
    total_count: int


# Forward reference resolution
DashboardStats.model_rebuild()
