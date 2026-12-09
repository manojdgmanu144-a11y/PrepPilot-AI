"""
Pydantic schemas for Candidate Profile (create / read / update).
"""
from __future__ import annotations
import json
from typing import Any
from pydantic import BaseModel, EmailStr, field_validator, model_validator
from app.models.user import ExperienceLevel, TargetRole


# ── Helpers ──────────────────────────────────────────────────────────────────

def _split_pipe(value: str | None) -> list[str]:
    """'Python|Java|SQL' → ['Python', 'Java', 'SQL']"""
    if not value:
        return []
    return [v.strip() for v in value.split("|") if v.strip()]


def _join_pipe(items: list[str]) -> str:
    """['Python', 'Java'] → 'Python|Java'"""
    return "|".join(i.strip() for i in items if i.strip())


def _parse_projects(raw: str | None) -> list[dict]:
    if not raw:
        return []
    try:
        result = json.loads(raw)
        return result if isinstance(result, list) else []
    except (json.JSONDecodeError, TypeError):
        return []


# ── Project sub-schema ───────────────────────────────────────────────────────

class ProjectItem(BaseModel):
    name: str
    description: str = ""
    tech: list[str] = []


# ── Create ───────────────────────────────────────────────────────────────────

class ProfileCreate(BaseModel):
    name: str
    email: EmailStr
    education: str | None = None
    university: str | None = None
    experience_level: ExperienceLevel = ExperienceLevel.BEGINNER
    target_role: TargetRole = TargetRole.SOFTWARE_DEVELOPER
    career_interests: str | None = None
    skills: list[str] = []
    programming_languages: list[str] = []
    projects: list[ProjectItem] = []

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Name cannot be empty")
        return v.strip()


# ── Update (all fields optional) ─────────────────────────────────────────────

class ProfileUpdate(BaseModel):
    name: str | None = None
    education: str | None = None
    university: str | None = None
    experience_level: ExperienceLevel | None = None
    target_role: TargetRole | None = None
    career_interests: str | None = None
    skills: list[str] | None = None
    programming_languages: list[str] | None = None
    projects: list[ProjectItem] | None = None


# ── Response ─────────────────────────────────────────────────────────────────

class ProfileResponse(BaseModel):
    id: int
    name: str
    email: str
    education: str | None
    university: str | None
    experience_level: ExperienceLevel
    target_role: TargetRole
    career_interests: str | None
    skills: list[str]
    programming_languages: list[str]
    projects: list[dict]
    has_resume: bool
    resume_summary: str | None
    created_at: Any
    updated_at: Any

    model_config = {"from_attributes": True}

    @model_validator(mode="before")
    @classmethod
    def expand_pipe_fields(cls, data: Any) -> Any:
        """Convert pipe-separated DB strings to lists before validation."""
        if hasattr(data, "__dict__"):
            # ORM object — convert to dict-like proxy
            obj = data
            return {
                "id": obj.id,
                "name": obj.name,
                "email": obj.email,
                "education": obj.education,
                "university": obj.university,
                "experience_level": obj.experience_level,
                "target_role": obj.target_role,
                "career_interests": obj.career_interests,
                "skills": _split_pipe(obj.skills),
                "programming_languages": _split_pipe(obj.programming_languages),
                "projects": _parse_projects(obj.projects),
                "has_resume": obj.has_resume,
                "resume_summary": obj.resume_summary,
                "created_at": obj.created_at,
                "updated_at": obj.updated_at,
            }
        return data
