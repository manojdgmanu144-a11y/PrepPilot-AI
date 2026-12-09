"""
Pydantic schemas for AI question generation and answer evaluation.
"""
from __future__ import annotations
from pydantic import BaseModel, Field, field_validator


# ── Shared enums ──────────────────────────────────────────────────────────────

class QuestionTypeEnum(str):
    TECHNICAL = "technical"
    BEHAVIOURAL = "behavioural"
    HR = "hr"
    PROJECT = "project"


class DifficultyEnum(str):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


# ── Question generation ───────────────────────────────────────────────────────

class GenerateQuestionsRequest(BaseModel):
    target_role: str = Field(..., min_length=1, max_length=60)
    experience_level: str = Field("beginner", pattern="^(beginner|intermediate|advanced)$")
    question_type: str = Field("technical", pattern="^(technical|behavioural|hr|project)$")
    skills: list[str] = Field(default_factory=list)
    num_questions: int = Field(5, ge=1, le=10)
    topic_hint: str | None = Field(None, max_length=120)

    @field_validator("skills")
    @classmethod
    def limit_skills(cls, v: list[str]) -> list[str]:
        return v[:20]


class QuestionItem(BaseModel):
    question: str
    category: str
    difficulty: str
    key_points: list[str] = []
    sample_answer: str = ""
    tips: str = ""


class GenerateQuestionsResponse(BaseModel):
    model_config = {"protected_namespaces": ()}
    questions: list[QuestionItem]
    mock_mode: bool
    model_id: str | None
    mock_warning: str | None = None


# ── Answer evaluation ─────────────────────────────────────────────────────────

class EvaluateAnswerRequest(BaseModel):
    question: str = Field(..., min_length=5, max_length=1000)
    candidate_answer: str = Field(..., max_length=5000)
    question_type: str = Field("technical", pattern="^(technical|behavioural|hr|project)$")
    experience_level: str = Field("beginner", pattern="^(beginner|intermediate|advanced)$")
    target_role: str = Field("software_developer", min_length=1, max_length=60)


class RubricScores(BaseModel):
    technical_correctness: float
    relevance: float
    conceptual_understanding: float
    completeness: float
    communication_clarity: float


class EvaluateAnswerResponse(BaseModel):
    scores: RubricScores
    overall_score: float
    strengths: list[str]
    weaknesses: list[str]
    missing_concepts: list[str]
    improved_answer: str
    verdict: str
    mock_mode: bool
    model_id: str | None
    mock_warning: str | None = None
    score_disclaimer: str = (
        "These scores reflect answer quality based on the rubric above. "
        "They do not predict hiring outcomes or guarantee interview success."
    )
