"""
Pydantic schemas for Mock Interview session endpoints.
"""
from __future__ import annotations
from typing import Any
from pydantic import BaseModel, Field


# ── Session creation ──────────────────────────────────────────────────────────

class InterviewStartRequest(BaseModel):
    profile_id: int
    target_role: str = Field(..., min_length=1, max_length=60)
    experience_level: str = Field("beginner", pattern="^(beginner|intermediate|advanced)$")
    question_type: str = Field("technical", pattern="^(technical|behavioural|hr|project)$")
    difficulty: str = Field("beginner", pattern="^(beginner|intermediate|advanced)$")
    num_questions: int = Field(5, ge=1, le=10)
    topic_hint: str | None = Field(None, max_length=120)


# ── Current question ──────────────────────────────────────────────────────────

class QuestionOut(BaseModel):
    id: int
    question_text: str
    question_type: str
    difficulty: str
    target_role: str
    topic: str | None
    sample_answer: str | None
    tips: str | None
    key_points: list[str]
    order_index: int
    is_answered: bool

    model_config = {"from_attributes": True}


# ── Evaluation out ────────────────────────────────────────────────────────────

class EvaluationOut(BaseModel):
    id: int
    question_text: str
    candidate_answer: str
    score_technical: float | None
    score_relevance: float | None
    score_understanding: float | None
    score_completeness: float | None
    score_communication: float | None
    overall_score: float | None
    strengths: list[str]
    weaknesses: list[str]
    missing_concepts: list[str]
    better_answer: str | None
    verdict: str | None
    mock_mode: bool = False
    score_disclaimer: str = (
        "These scores reflect written answer quality against the rubric. "
        "They do not predict hiring decisions or interview outcomes."
    )

    model_config = {"from_attributes": True}


# ── Session state ─────────────────────────────────────────────────────────────

class SessionStateResponse(BaseModel):
    session_id: int
    status: str
    target_role: str
    experience_level: str
    question_type: str
    difficulty: str
    total_questions: int
    answered_questions: int
    current_question_index: int
    average_score: float | None
    current_question: QuestionOut | None
    mock_mode: bool


# ── Answer submission ─────────────────────────────────────────────────────────

class SubmitAnswerRequest(BaseModel):
    answer: str = Field(..., min_length=1, max_length=5000)


class SubmitAnswerResponse(BaseModel):
    evaluation: EvaluationOut
    session_id: int
    answered_questions: int
    total_questions: int
    is_complete: bool


# ── Completion ────────────────────────────────────────────────────────────────

class InterviewResultsResponse(BaseModel):
    session_id: int
    status: str
    target_role: str
    experience_level: str
    total_questions: int
    answered_questions: int
    average_score: float | None
    evaluations: list[EvaluationOut]
    overall_verdict: str
    mock_mode: bool
    score_disclaimer: str = (
        "These scores reflect written answer quality only. "
        "They do not predict hiring decisions or interview outcomes."
    )
