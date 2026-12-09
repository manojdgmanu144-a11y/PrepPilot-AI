"""
Candidate Profile REST API endpoints.

POST   /api/v1/profiles          — create a new profile
GET    /api/v1/profiles/{id}     — retrieve a profile by id
PATCH  /api/v1/profiles/{id}     — partial update of a profile
"""
from __future__ import annotations
from fastapi import APIRouter, HTTPException, status

from app.dependencies import DBSession
from app.schemas.profile import ProfileCreate, ProfileUpdate, ProfileResponse
from app.crud.crud_user import (
    create_user,
    get_user_by_id,
    get_user_by_email,
    update_user,
)

router = APIRouter(prefix="/profiles", tags=["profiles"])


@router.post(
    "",
    response_model=ProfileResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new candidate profile",
)
async def create_profile(payload: ProfileCreate, db: DBSession) -> ProfileResponse:
    existing = await get_user_by_email(db, payload.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A profile with email '{payload.email}' already exists. Use PATCH to update it.",
        )
    user = await create_user(db, payload)
    return ProfileResponse.model_validate(user)


@router.get(
    "/{profile_id}",
    response_model=ProfileResponse,
    summary="Retrieve a candidate profile",
)
async def get_profile(profile_id: int, db: DBSession) -> ProfileResponse:
    user = await get_user_by_id(db, profile_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )
    return ProfileResponse.model_validate(user)


@router.patch(
    "/{profile_id}",
    response_model=ProfileResponse,
    summary="Partially update a candidate profile",
)
async def patch_profile(
    profile_id: int, payload: ProfileUpdate, db: DBSession
) -> ProfileResponse:
    user = await get_user_by_id(db, profile_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )
    user = await update_user(db, user, payload)
    return ProfileResponse.model_validate(user)
