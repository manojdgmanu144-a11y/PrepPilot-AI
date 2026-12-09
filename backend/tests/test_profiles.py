"""
Tests for Candidate Profile API endpoints.
"""
import pytest
from httpx import AsyncClient


VALID_PROFILE = {
    "name": "Priya Sharma",
    "email": "priya.sharma@example.com",
    "education": "B.Tech",
    "university": "IIT Delhi",
    "experience_level": "intermediate",
    "target_role": "python_developer",
    "career_interests": "Machine learning and backend development",
    "skills": ["Django", "FastAPI", "Machine Learning"],
    "programming_languages": ["Python", "SQL"],
    "projects": [
        {"name": "ML Pipeline", "description": "End-to-end ML pipeline", "tech": ["Python", "Scikit-learn"]}
    ],
}


@pytest.mark.asyncio
async def test_create_profile(client: AsyncClient):
    response = await client.post("/api/v1/profiles", json=VALID_PROFILE)
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["name"] == "Priya Sharma"
    assert data["email"] == "priya.sharma@example.com"
    assert data["id"] > 0
    assert "Django" in data["skills"]
    assert "Python" in data["programming_languages"]
    assert len(data["projects"]) == 1
    assert data["has_resume"] is False


@pytest.mark.asyncio
async def test_create_profile_duplicate_email(client: AsyncClient):
    await client.post("/api/v1/profiles", json=VALID_PROFILE)
    response = await client.post("/api/v1/profiles", json=VALID_PROFILE)
    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


@pytest.mark.asyncio
async def test_create_profile_missing_name(client: AsyncClient):
    bad = {**VALID_PROFILE, "name": ""}
    response = await client.post("/api/v1/profiles", json=bad)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_profile_invalid_email(client: AsyncClient):
    bad = {**VALID_PROFILE, "email": "not-an-email"}
    response = await client.post("/api/v1/profiles", json=bad)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_get_profile(client: AsyncClient):
    create_resp = await client.post("/api/v1/profiles", json=VALID_PROFILE)
    profile_id = create_resp.json()["id"]

    response = await client.get(f"/api/v1/profiles/{profile_id}")
    assert response.status_code == 200
    assert response.json()["id"] == profile_id


@pytest.mark.asyncio
async def test_get_profile_not_found(client: AsyncClient):
    response = await client.get("/api/v1/profiles/99999")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_patch_profile(client: AsyncClient):
    create_resp = await client.post("/api/v1/profiles", json=VALID_PROFILE)
    profile_id = create_resp.json()["id"]

    patch_data = {
        "name": "Priya S. Updated",
        "skills": ["FastAPI", "Docker", "Kubernetes"],
    }
    response = await client.patch(f"/api/v1/profiles/{profile_id}", json=patch_data)
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Priya S. Updated"
    assert "Docker" in data["skills"]
    # Email should be unchanged
    assert data["email"] == VALID_PROFILE["email"]


@pytest.mark.asyncio
async def test_patch_profile_not_found(client: AsyncClient):
    response = await client.patch("/api/v1/profiles/99999", json={"name": "Nobody"})
    assert response.status_code == 404
