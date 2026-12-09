"""
User / Candidate Profile ORM model.
"""
from sqlalchemy import String, Text, Enum as SAEnum, Boolean
from sqlalchemy.orm import Mapped, mapped_column
import enum
from app.models.base import Base, TimestampMixin


class ExperienceLevel(str, enum.Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class TargetRole(str, enum.Enum):
    SOFTWARE_DEVELOPER = "software_developer"
    JAVA_DEVELOPER = "java_developer"
    PYTHON_DEVELOPER = "python_developer"
    DATA_ANALYST = "data_analyst"
    AI_ML_ENGINEER = "ai_ml_engineer"


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # ── Basic info ────────────────────────────────────────────────────────────
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)

    # ── Education ────────────────────────────────────────────────────────────
    education: Mapped[str | None] = mapped_column(String(255), nullable=True)   # degree / qualification
    university: Mapped[str | None] = mapped_column(String(255), nullable=True)  # institution name

    # ── Career ───────────────────────────────────────────────────────────────
    experience_level: Mapped[ExperienceLevel] = mapped_column(
        SAEnum(ExperienceLevel), nullable=False, default=ExperienceLevel.BEGINNER
    )
    target_role: Mapped[TargetRole] = mapped_column(
        SAEnum(TargetRole), nullable=False, default=TargetRole.SOFTWARE_DEVELOPER
    )
    career_interests: Mapped[str | None] = mapped_column(Text, nullable=True)   # free-text paragraph

    # ── Skills (pipe-separated strings for SQLite portability) ───────────────
    skills: Mapped[str | None] = mapped_column(Text, nullable=True)             # e.g. "Machine Learning|FastAPI"
    programming_languages: Mapped[str | None] = mapped_column(Text, nullable=True)  # e.g. "Python|Java|SQL"

    # ── Projects (JSON-encoded list stored as Text) ───────────────────────────
    projects: Mapped[str | None] = mapped_column(Text, nullable=True)           # JSON: [{name, description, tech}]

    # ── Resume ───────────────────────────────────────────────────────────────
    # Structured summary extracted from PDF — NOT the raw resume text
    resume_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    has_resume: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
