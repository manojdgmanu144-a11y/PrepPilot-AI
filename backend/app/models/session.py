"""
Interview Session ORM model — extended for Phase 5.
"""
from sqlalchemy import String, Integer, Float, ForeignKey, Enum as SAEnum, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum
from app.models.base import Base, TimestampMixin


class SessionStatus(str, enum.Enum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class InterviewSession(Base, TimestampMixin):
    __tablename__ = "interview_sessions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    target_role: Mapped[str] = mapped_column(String(60), nullable=False)
    experience_level: Mapped[str] = mapped_column(String(30), nullable=False)
    question_type: Mapped[str] = mapped_column(String(30), nullable=False, default="technical")
    difficulty: Mapped[str] = mapped_column(String(30), nullable=False, default="beginner")

    status: Mapped[SessionStatus] = mapped_column(
        SAEnum(SessionStatus), nullable=False, default=SessionStatus.IN_PROGRESS
    )
    total_questions: Mapped[int] = mapped_column(Integer, default=0)
    answered_questions: Mapped[int] = mapped_column(Integer, default=0)
    current_question_index: Mapped[int] = mapped_column(Integer, default=0)
    average_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    # JSON-encoded list of question IDs in session order
    question_ids_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    evaluations: Mapped[list["Evaluation"]] = relationship(  # noqa: F821
        "Evaluation", back_populates="session", cascade="all, delete-orphan"
    )
