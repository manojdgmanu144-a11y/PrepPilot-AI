"""
Interview Question ORM model — extended for Phase 5.
"""
from sqlalchemy import String, Text, Enum as SAEnum, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
import enum
from app.models.base import Base, TimestampMixin


class QuestionType(str, enum.Enum):
    TECHNICAL = "technical"
    BEHAVIOURAL = "behavioural"
    HR = "hr"
    PROJECT = "project"


class DifficultyLevel(str, enum.Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class Question(Base, TimestampMixin):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    session_id: Mapped[int | None] = mapped_column(
        ForeignKey("interview_sessions.id"), nullable=True, index=True
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    question_type: Mapped[QuestionType] = mapped_column(SAEnum(QuestionType), nullable=False)
    difficulty: Mapped[DifficultyLevel] = mapped_column(SAEnum(DifficultyLevel), nullable=False)
    target_role: Mapped[str] = mapped_column(String(60), nullable=False)
    topic: Mapped[str | None] = mapped_column(String(120), nullable=True)
    sample_answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    tips: Mapped[str | None] = mapped_column(Text, nullable=True)
    # JSON-encoded list of key point strings
    key_points_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    # Whether the candidate has answered this question
    is_answered: Mapped[bool] = mapped_column(default=False)
