"""
Pydantic schemas for Resume upload and extraction results.
"""
from __future__ import annotations
from pydantic import BaseModel
from app.schemas.profile import ProjectItem


class ExtractedResume(BaseModel):
    """Structured data extracted from a PDF resume."""
    raw_text_length: int                      # character count of extracted text (no raw text stored)
    name: str | None = None
    email: str | None = None
    education: str | None = None
    university: str | None = None
    skills: list[str] = []
    programming_languages: list[str] = []
    projects: list[ProjectItem] = []
    career_interests: str | None = None
    summary: str | None = None               # one-paragraph AI-ready summary (Phase 3)
    extraction_warnings: list[str] = []      # e.g. "No text found on page 3"


class ResumeUploadResponse(BaseModel):
    """Response returned after a successful resume upload."""
    message: str
    profile_id: int
    extracted: ExtractedResume


class ApplyResumeRequest(BaseModel):
    """
    Ask the backend to apply extracted resume fields to an existing profile.
    The client sends back the (possibly edited) ExtractedResume.
    """
    profile_id: int
    extracted: ExtractedResume
    overwrite_skills: bool = True
    overwrite_projects: bool = True
