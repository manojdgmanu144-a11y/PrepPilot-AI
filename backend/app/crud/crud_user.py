"""
Database CRUD operations for User / Candidate Profile.
Pure DB layer — no business logic here.
"""
from __future__ import annotations
import json
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.profile import ProfileCreate, ProfileUpdate, _join_pipe


async def get_user_by_id(db: AsyncSession, user_id: int) -> User | None:
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def create_user(db: AsyncSession, data: ProfileCreate) -> User:
    user = User(
        name=data.name,
        email=data.email,
        education=data.education,
        university=data.university,
        experience_level=data.experience_level,
        target_role=data.target_role,
        career_interests=data.career_interests,
        skills=_join_pipe(data.skills),
        programming_languages=_join_pipe(data.programming_languages),
        projects=json.dumps([p.model_dump() for p in data.projects]) if data.projects else None,
    )
    db.add(user)
    await db.flush()   # assign id without committing — commit happens in get_db dependency
    await db.refresh(user)
    return user


async def update_user(db: AsyncSession, user: User, data: ProfileUpdate) -> User:
    if data.name is not None:
        user.name = data.name
    if data.education is not None:
        user.education = data.education
    if data.university is not None:
        user.university = data.university
    if data.experience_level is not None:
        user.experience_level = data.experience_level
    if data.target_role is not None:
        user.target_role = data.target_role
    if data.career_interests is not None:
        user.career_interests = data.career_interests
    if data.skills is not None:
        user.skills = _join_pipe(data.skills)
    if data.programming_languages is not None:
        user.programming_languages = _join_pipe(data.programming_languages)
    if data.projects is not None:
        user.projects = json.dumps([p.model_dump() for p in data.projects])
    await db.flush()
    await db.refresh(user)
    return user


async def set_resume_data(
    db: AsyncSession,
    user: User,
    *,
    skills: list[str] | None = None,
    programming_languages: list[str] | None = None,
    projects_json: str | None = None,
    resume_summary: str | None = None,
    education: str | None = None,
    university: str | None = None,
    overwrite_skills: bool = True,
    overwrite_projects: bool = True,
) -> User:
    """Apply extracted resume data to a user record."""
    if skills is not None and overwrite_skills:
        user.skills = _join_pipe(skills)
    if programming_languages is not None and overwrite_skills:
        user.programming_languages = _join_pipe(programming_languages)
    if projects_json is not None and overwrite_projects:
        user.projects = projects_json
    if resume_summary is not None:
        user.resume_summary = resume_summary
    if education and not user.education:
        user.education = education
    if university and not user.university:
        user.university = university
    user.has_resume = True
    await db.flush()
    await db.refresh(user)
    return user
