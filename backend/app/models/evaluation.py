"""
Answer Evaluation ORM model — extended for Phase 5.
"""
from sqlalchemy import Text, Float, Integer, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class Evaluation(Base, TimestampMixin):
    __tablename__ = "evaluations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("interview_sessions.id"), nullable=False, index=True
    )
    question_id: Mapped[int | None] = mapped_column(
        ForeignKey("questions.id"), nullable=True
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    candidate_answer: Mapped[str] = mapped_column(Text, nullable=False)

    # Rubric scores (0–10 each)
    score_technical: Mapped[float | None] = mapped_column(Float, nullable=True)
    score_relevance: Mapped[float | None] = mapped_column(Float, nullable=True)
    score_understanding: Mapped[float | None] = mapped_column(Float, nullable=True)
    score_completeness: Mapped[float | None] = mapped_column(Float, nullable=True)
    score_communication: Mapped[float | None] = mapped_column(Float, nullable=True)
    overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    # AI-generated feedback
    feedback: Mapped[str | None] = mapped_column(Text, nullable=True)       # combined feedback text
    strengths: Mapped[str | None] = mapped_column(Text, nullable=True)      # JSON list
    weaknesses: Mapped[str | None] = mapped_column(Text, nullable=True)     # JSON list
    missing_concepts: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON list
    better_answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    verdict: Mapped[str | None] = mapped_column(String(30), nullable=True)
    topic: Mapped[str | None] = mapped_column(String(120), nullable=True)

    session: Mapped["InterviewSession"] = relationship(  # noqa: F821
        "InterviewSession", back_populates="evaluations"
    )
