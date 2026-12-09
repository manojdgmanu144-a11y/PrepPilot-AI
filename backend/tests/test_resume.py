"""
Tests for Resume upload and extraction endpoints.
Uses a minimal synthetic PDF generated in-memory via PyMuPDF.
"""
import io
import pytest
import fitz
from httpx import AsyncClient


def _make_pdf(text: str) -> bytes:
    """Create a minimal valid PDF in memory containing the given text."""
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 100), text, fontsize=11)
    buf = io.BytesIO()
    doc.save(buf)
    doc.close()
    return buf.getvalue()


PROFILE_DATA = {
    "name": "Rahul Dev",
    "email": "rahul.dev@example.com",
    "experience_level": "beginner",
    "target_role": "software_developer",
}

RESUME_TEXT = """Rahul Dev
rahul.dev@resume.com

Summary
Passionate software developer with experience in Python and Java.

Education
B.Tech Computer Science
IIT Bombay

Technical Skills
Python, Java, SQL, React, Django, FastAPI, Docker

Projects
Inventory Management System
Built a REST API using FastAPI and SQLite for inventory tracking.
Technologies: Python, FastAPI, SQLite

Personal Portfolio Website
Developed a portfolio using React and deployed on AWS.
Technologies: React, JavaScript, AWS
"""


@pytest.mark.asyncio
async def test_upload_valid_pdf(client: AsyncClient):
    # Create a profile first
    create_resp = await client.post("/api/v1/profiles", json=PROFILE_DATA)
    assert create_resp.status_code == 201
    profile_id = create_resp.json()["id"]

    pdf_bytes = _make_pdf(RESUME_TEXT)
    response = await client.post(
        f"/api/v1/resume/upload/{profile_id}",
        files={"file": ("resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["profile_id"] == profile_id
    extracted = data["extracted"]
    assert extracted["raw_text_length"] > 0
    # Skills and languages should be extracted from the RESUME_TEXT
    combined = extracted["skills"] + extracted["programming_languages"]
    assert len(combined) > 0


@pytest.mark.asyncio
async def test_upload_profile_not_found(client: AsyncClient):
    pdf_bytes = _make_pdf("Test resume content")
    response = await client.post(
        "/api/v1/resume/upload/99999",
        files={"file": ("resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_upload_invalid_file_type(client: AsyncClient):
    create_resp = await client.post("/api/v1/profiles", json={**PROFILE_DATA, "email": "txt@example.com"})
    profile_id = create_resp.json()["id"]

    response = await client.post(
        f"/api/v1/resume/upload/{profile_id}",
        files={"file": ("resume.txt", b"plain text content", "text/plain")},
    )
    assert response.status_code == 400
    assert "PDF" in response.json()["detail"]


@pytest.mark.asyncio
async def test_upload_empty_file(client: AsyncClient):
    create_resp = await client.post("/api/v1/profiles", json={**PROFILE_DATA, "email": "empty@example.com"})
    profile_id = create_resp.json()["id"]

    response = await client.post(
        f"/api/v1/resume/upload/{profile_id}",
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_upload_fake_pdf(client: AsyncClient):
    """A file with .pdf extension but invalid magic bytes should be rejected."""
    create_resp = await client.post("/api/v1/profiles", json={**PROFILE_DATA, "email": "fake@example.com"})
    profile_id = create_resp.json()["id"]

    response = await client.post(
        f"/api/v1/resume/upload/{profile_id}",
        files={"file": ("fake.pdf", b"This is not a PDF file content", "application/pdf")},
    )
    assert response.status_code == 400
    assert "magic bytes" in response.json()["detail"]


@pytest.mark.asyncio
async def test_apply_resume(client: AsyncClient):
    create_resp = await client.post("/api/v1/profiles", json={**PROFILE_DATA, "email": "apply@example.com"})
    profile_id = create_resp.json()["id"]

    payload = {
        "profile_id": profile_id,
        "extracted": {
            "raw_text_length": 500,
            "skills": ["FastAPI", "Docker"],
            "programming_languages": ["Python", "SQL"],
            "projects": [{"name": "Test Project", "description": "A test", "tech": ["Python"]}],
            "education": "B.Tech",
            "university": "IIT Bombay",
            "extraction_warnings": [],
        },
        "overwrite_skills": True,
        "overwrite_projects": True,
    }
    response = await client.post("/api/v1/resume/apply", json=payload)
    assert response.status_code == 200

    # Verify the profile was updated
    profile_resp = await client.get(f"/api/v1/profiles/{profile_id}")
    profile = profile_resp.json()
    assert profile["has_resume"] is True
    assert "FastAPI" in profile["skills"]
    assert "Python" in profile["programming_languages"]


@pytest.mark.asyncio
async def test_delete_resume(client: AsyncClient):
    create_resp = await client.post("/api/v1/profiles", json={**PROFILE_DATA, "email": "del@example.com"})
    profile_id = create_resp.json()["id"]

    # Apply resume data first
    await client.post("/api/v1/resume/apply", json={
        "profile_id": profile_id,
        "extracted": {"raw_text_length": 100, "extraction_warnings": [], "skills": ["Python"]},
    })

    # Delete it
    del_resp = await client.delete(f"/api/v1/resume/{profile_id}")
    assert del_resp.status_code == 204

    # has_resume should now be False
    profile = (await client.get(f"/api/v1/profiles/{profile_id}")).json()
    assert profile["has_resume"] is False


@pytest.mark.asyncio
async def test_resume_extraction_logic():
    """Unit test for the extraction service directly (no HTTP layer)."""
    from app.services.resume_service import extract_from_bytes

    pdf_bytes = _make_pdf(RESUME_TEXT)
    result = extract_from_bytes(pdf_bytes)

    assert result.raw_text_length > 0
    # At minimum, Python should be detected as a language
    all_skills = result.skills + result.programming_languages
    skill_names_lower = [s.lower() for s in all_skills]
    assert any("python" in s for s in skill_names_lower)
