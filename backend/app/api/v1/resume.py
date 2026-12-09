"""
Resume upload and extraction REST API endpoints.

POST /api/v1/resume/upload/{profile_id}  — upload PDF, extract fields, return structured data
POST /api/v1/resume/apply                — apply (possibly edited) extracted fields to profile
DELETE /api/v1/resume/{profile_id}       — remove resume data from a profile
"""
from __future__ import annotations
import json
import logging

from fastapi import APIRouter, HTTPException, UploadFile, File, status

from app.dependencies import DBSession
from app.schemas.resume import ResumeUploadResponse, ApplyResumeRequest, ExtractedResume
from app.crud.crud_user import get_user_by_id, set_resume_data
from app.utils.pdf_validator import validate_pdf
from app.services.resume_service import extract_from_bytes

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/resume", tags=["resume"])


@router.post(
    "/upload/{profile_id}",
    response_model=ResumeUploadResponse,
    summary="Upload a PDF resume and extract structured information",
)
async def upload_resume(
    profile_id: int,
    db: DBSession,
    file: UploadFile = File(..., description="PDF resume file (max 5 MB)"),
) -> ResumeUploadResponse:
    # 1. Verify profile exists
    user = await get_user_by_id(db, profile_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )

    # 2. Validate the uploaded file
    pdf_bytes = await validate_pdf(file)

    # 3. Extract structured data
    extracted = extract_from_bytes(pdf_bytes)

    # 4. Log any warnings (without logging any personal data)
    if extracted.extraction_warnings:
        logger.warning(
            "Resume extraction warnings for profile %d: %s",
            profile_id,
            extracted.extraction_warnings,
        )

    # Explicitly clear raw text — we only keep structured fields
    del pdf_bytes

    return ResumeUploadResponse(
        message="Resume uploaded and processed successfully.",
        profile_id=profile_id,
        extracted=extracted,
    )


@router.post(
    "/apply",
    summary="Apply (possibly user-edited) extracted resume data to a profile",
)
async def apply_resume(payload: ApplyResumeRequest, db: DBSession) -> dict:
    user = await get_user_by_id(db, payload.profile_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {payload.profile_id} not found.",
        )

    ext = payload.extracted
    projects_json = (
        json.dumps([p.model_dump() for p in ext.projects]) if ext.projects else None
    )

    # Build a minimal resume summary (Phase 3 will replace this with Granite)
    summary_parts = []
    if ext.education:
        summary_parts.append(f"Education: {ext.education}")
    if ext.skills:
        summary_parts.append(f"Skills: {', '.join(ext.skills[:8])}")
    if ext.programming_languages:
        summary_parts.append(f"Languages: {', '.join(ext.programming_languages[:5])}")
    resume_summary = " | ".join(summary_parts) if summary_parts else None

    await set_resume_data(
        db,
        user,
        skills=ext.skills or None,
        programming_languages=ext.programming_languages or None,
        projects_json=projects_json,
        resume_summary=resume_summary,
        education=ext.education,
        university=ext.university,
        overwrite_skills=payload.overwrite_skills,
        overwrite_projects=payload.overwrite_projects,
    )

    return {"message": "Resume data applied to profile successfully.", "profile_id": payload.profile_id}


@router.delete(
    "/{profile_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Remove resume data from a profile",
)
async def delete_resume(profile_id: int, db: DBSession) -> None:
    user = await get_user_by_id(db, profile_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )
    user.has_resume = False
    user.resume_summary = None
    # Note: we do NOT clear skills/projects — the user may want to keep them
    await db.flush()
