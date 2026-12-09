"""
Phase 5 — Interview session API tests.

All AI calls are bypassed because AI_MOCK_MODE is forced True in the test
environment via monkeypatching the settings object.  This keeps tests
deterministic and fast while verifying the full HTTP→service→DB pipeline.
"""
from __future__ import annotations
import json
import pytest
import pytest_asyncio
from unittest.mock import patch, AsyncMock, MagicMock
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import app
from app.database import get_db
from app.models.base import Base
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

# ── In-memory test DB ─────────────────────────────────────────────────────────

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"
_test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
_TestSession = async_sessionmaker(
    bind=_test_engine, class_=AsyncSession, expire_on_commit=False
)


@pytest_asyncio.fixture(scope="function")
async def db_session():
    async with _test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with _TestSession() as session:
        yield session
    async with _test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession):
    async def _override():
        yield db_session

    app.dependency_overrides[get_db] = _override
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac
    app.dependency_overrides.clear()


# ── Shared mock helpers ────────────────────────────────────────────────────────

MOCK_QUESTIONS_RESULT = {
    "questions": [
        {
            "question": "Explain the difference between a list and a tuple in Python.",
            "category": "technical",
            "difficulty": "beginner",
            "topic": "Python basics",
            "sample_answer": "Lists are mutable; tuples are immutable.",
            "tips": "Use tuples for fixed data.",
            "key_points": ["mutability", "hashable"],
            "target_role": "python_developer",
        },
        {
            "question": "What is a decorator in Python?",
            "category": "technical",
            "difficulty": "beginner",
            "topic": "Python advanced",
            "sample_answer": "A decorator wraps a function to add behaviour.",
            "tips": "Think about @staticmethod.",
            "key_points": ["wrapper", "higher-order function"],
            "target_role": "python_developer",
        },
        {
            "question": "Tell me about a challenging project.",
            "category": "behavioural",
            "difficulty": "beginner",
            "topic": "Behavioural",
            "sample_answer": "Use STAR method.",
            "tips": "Be specific.",
            "key_points": ["situation", "task", "action", "result"],
            "target_role": "python_developer",
        },
    ],
    "mock_mode": True,
    "retrieval_grounded": False,
    "sources": [],
}

MOCK_EVAL_RESULT = {
    "scores": {
        "technical_correctness": 7.0,
        "relevance": 8.0,
        "conceptual_understanding": 7.5,
        "completeness": 6.5,
        "communication_clarity": 8.0,
    },
    "overall_score": 7.4,
    "strengths": ["Clear explanation", "Good examples"],
    "weaknesses": ["Missing edge cases"],
    "missing_concepts": ["thread safety"],
    "improved_answer": "An improved answer would mention…",
    "verdict": "good",
    "mock_mode": True,
    "model_id": None,
}


async def _create_test_profile(client: AsyncClient) -> int:
    """Helper: create a minimal profile and return its ID."""
    r = await client.post("/api/v1/profiles", json={
        "name": "Test Candidate",
        "email": "test@example.com",
        "target_role": "python_developer",
        "experience_level": "beginner",
    })
    assert r.status_code == 201, r.text
    return r.json()["id"]


# ══════════════════════════════════════════════════════════════════════════════
#  1. Session creation
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_start_interview_creates_session(client: AsyncClient):
    """POST /interviews/start returns 201 and a valid session state."""
    profile_id = await _create_test_profile(client)

    with patch(
        "app.services.interview_service.generate_questions",
        new_callable=AsyncMock,
        return_value=MOCK_QUESTIONS_RESULT,
    ):
        r = await client.post("/api/v1/interviews/start", json={
            "profile_id": profile_id,
            "target_role": "python_developer",
            "experience_level": "beginner",
            "question_type": "technical",
            "difficulty": "beginner",
            "num_questions": 3,
        })

    assert r.status_code == 201, r.text
    body = r.json()
    assert body["session_id"] > 0
    assert body["status"] == "in_progress"
    assert body["total_questions"] == 3
    assert body["answered_questions"] == 0
    assert body["current_question_index"] == 0
    assert body["current_question"] is not None
    assert len(body["current_question"]["question_text"]) > 0


@pytest.mark.asyncio
async def test_start_interview_unknown_profile(client: AsyncClient):
    """POST /interviews/start with unknown profile_id returns 404."""
    with patch(
        "app.services.interview_service.generate_questions",
        new_callable=AsyncMock,
        return_value=MOCK_QUESTIONS_RESULT,
    ):
        r = await client.post("/api/v1/interviews/start", json={
            "profile_id": 99999,
            "target_role": "python_developer",
            "experience_level": "beginner",
            "question_type": "technical",
            "difficulty": "beginner",
            "num_questions": 3,
        })
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_start_interview_invalid_num_questions(client: AsyncClient):
    """num_questions=0 should fail Pydantic validation (422)."""
    profile_id = await _create_test_profile(client)
    r = await client.post("/api/v1/interviews/start", json={
        "profile_id": profile_id,
        "target_role": "python_developer",
        "experience_level": "beginner",
        "question_type": "technical",
        "difficulty": "beginner",
        "num_questions": 0,
    })
    assert r.status_code == 422


# ══════════════════════════════════════════════════════════════════════════════
#  2. Session retrieval
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_get_session_state(client: AsyncClient):
    """GET /interviews/{id} returns the current state."""
    profile_id = await _create_test_profile(client)

    with patch(
        "app.services.interview_service.generate_questions",
        new_callable=AsyncMock,
        return_value=MOCK_QUESTIONS_RESULT,
    ):
        start_r = await client.post("/api/v1/interviews/start", json={
            "profile_id": profile_id,
            "target_role": "python_developer",
            "experience_level": "beginner",
            "question_type": "technical",
            "difficulty": "beginner",
            "num_questions": 3,
        })
    session_id = start_r.json()["session_id"]

    r = await client.get(f"/api/v1/interviews/{session_id}")
    assert r.status_code == 200
    body = r.json()
    assert body["session_id"] == session_id
    assert body["current_question"] is not None


@pytest.mark.asyncio
async def test_get_session_not_found(client: AsyncClient):
    """GET /interviews/9999 returns 404."""
    r = await client.get("/api/v1/interviews/9999")
    assert r.status_code == 404


# ══════════════════════════════════════════════════════════════════════════════
#  3. Answer submission
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_submit_answer_returns_evaluation(client: AsyncClient):
    """POST /answer returns evaluation with scores and feedback."""
    profile_id = await _create_test_profile(client)

    with patch(
        "app.services.interview_service.generate_questions",
        new_callable=AsyncMock,
        return_value=MOCK_QUESTIONS_RESULT,
    ):
        start_r = await client.post("/api/v1/interviews/start", json={
            "profile_id": profile_id,
            "target_role": "python_developer",
            "experience_level": "beginner",
            "question_type": "technical",
            "difficulty": "beginner",
            "num_questions": 3,
        })
    session_id = start_r.json()["session_id"]

    with patch(
        "app.services.interview_service.evaluate_answer",
        new_callable=AsyncMock,
        return_value=MOCK_EVAL_RESULT,
    ):
        r = await client.post(
            f"/api/v1/interviews/{session_id}/answer",
            json={"answer": "Lists are mutable while tuples are immutable."},
        )

    assert r.status_code == 200, r.text
    body = r.json()
    assert "evaluation" in body
    ev = body["evaluation"]
    assert ev["overall_score"] == 7.4
    assert isinstance(ev["strengths"], list)
    assert isinstance(ev["weaknesses"], list)
    assert ev["verdict"] == "good"
    assert body["answered_questions"] == 1
    assert body["total_questions"] == 3
    assert body["is_complete"] is False


@pytest.mark.asyncio
async def test_submit_empty_answer_rejected(client: AsyncClient):
    """Empty string answer must be rejected (422)."""
    profile_id = await _create_test_profile(client)
    with patch(
        "app.services.interview_service.generate_questions",
        new_callable=AsyncMock,
        return_value=MOCK_QUESTIONS_RESULT,
    ):
        start_r = await client.post("/api/v1/interviews/start", json={
            "profile_id": profile_id,
            "target_role": "python_developer",
            "experience_level": "beginner",
            "question_type": "technical",
            "difficulty": "beginner",
            "num_questions": 3,
        })
    session_id = start_r.json()["session_id"]

    r = await client.post(
        f"/api/v1/interviews/{session_id}/answer",
        json={"answer": ""},
    )
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_submit_answer_invalid_session(client: AsyncClient):
    """Submitting to a non-existent session returns 404."""
    r = await client.post(
        "/api/v1/interviews/9999/answer",
        json={"answer": "Some answer text here."},
    )
    assert r.status_code == 404


# ══════════════════════════════════════════════════════════════════════════════
#  4. Answer evaluation persistence
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_evaluation_persisted_in_db(client: AsyncClient, db_session: AsyncSession):
    """After submitting, the evaluation is fetchable via /complete."""
    profile_id = await _create_test_profile(client)

    with patch(
        "app.services.interview_service.generate_questions",
        new_callable=AsyncMock,
        return_value={**MOCK_QUESTIONS_RESULT, "questions": [MOCK_QUESTIONS_RESULT["questions"][0]]},
    ):
        start_r = await client.post("/api/v1/interviews/start", json={
            "profile_id": profile_id,
            "target_role": "python_developer",
            "experience_level": "beginner",
            "question_type": "technical",
            "difficulty": "beginner",
            "num_questions": 1,
        })
    session_id = start_r.json()["session_id"]

    with patch(
        "app.services.interview_service.evaluate_answer",
        new_callable=AsyncMock,
        return_value=MOCK_EVAL_RESULT,
    ):
        await client.post(
            f"/api/v1/interviews/{session_id}/answer",
            json={"answer": "Lists are mutable."},
        )

    complete_r = await client.post(f"/api/v1/interviews/{session_id}/complete")
    assert complete_r.status_code == 200
    body = complete_r.json()
    assert len(body["evaluations"]) == 1
    assert body["evaluations"][0]["overall_score"] == 7.4


# ══════════════════════════════════════════════════════════════════════════════
#  5. Session progression — next question
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_next_question_advances_index(client: AsyncClient):
    """After answering Q1, /next returns Q2."""
    profile_id = await _create_test_profile(client)

    with patch(
        "app.services.interview_service.generate_questions",
        new_callable=AsyncMock,
        return_value=MOCK_QUESTIONS_RESULT,
    ):
        start_r = await client.post("/api/v1/interviews/start", json={
            "profile_id": profile_id,
            "target_role": "python_developer",
            "experience_level": "beginner",
            "question_type": "technical",
            "difficulty": "beginner",
            "num_questions": 3,
        })
    session_id = start_r.json()["session_id"]

    with patch(
        "app.services.interview_service.evaluate_answer",
        new_callable=AsyncMock,
        return_value=MOCK_EVAL_RESULT,
    ):
        await client.post(
            f"/api/v1/interviews/{session_id}/answer",
            json={"answer": "Lists are mutable."},
        )

    next_r = await client.post(f"/api/v1/interviews/{session_id}/next")
    assert next_r.status_code == 200
    body = next_r.json()
    assert body["current_question_index"] == 1
    assert body["current_question"] is not None


# ══════════════════════════════════════════════════════════════════════════════
#  6. Interview completion
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_complete_interview(client: AsyncClient):
    """POST /complete marks session complete and computes average score."""
    profile_id = await _create_test_profile(client)

    with patch(
        "app.services.interview_service.generate_questions",
        new_callable=AsyncMock,
        return_value={**MOCK_QUESTIONS_RESULT, "questions": [MOCK_QUESTIONS_RESULT["questions"][0]]},
    ):
        start_r = await client.post("/api/v1/interviews/start", json={
            "profile_id": profile_id,
            "target_role": "python_developer",
            "experience_level": "beginner",
            "question_type": "technical",
            "difficulty": "beginner",
            "num_questions": 1,
        })
    session_id = start_r.json()["session_id"]

    with patch(
        "app.services.interview_service.evaluate_answer",
        new_callable=AsyncMock,
        return_value=MOCK_EVAL_RESULT,
    ):
        await client.post(
            f"/api/v1/interviews/{session_id}/answer",
            json={"answer": "Lists are mutable."},
        )

    r = await client.post(f"/api/v1/interviews/{session_id}/complete")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "completed"
    assert body["average_score"] == 7.4
    assert body["overall_verdict"] in {"excellent", "good", "needs_improvement", "incomplete"}


@pytest.mark.asyncio
async def test_complete_nonexistent_session(client: AsyncClient):
    """POST /complete on unknown session_id returns 404."""
    r = await client.post("/api/v1/interviews/9999/complete")
    assert r.status_code == 404


# ══════════════════════════════════════════════════════════════════════════════
#  7. Duplicate-answer guard
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_cannot_answer_same_question_twice(client: AsyncClient):
    """Submitting a second answer to an already-answered question returns 400."""
    profile_id = await _create_test_profile(client)

    with patch(
        "app.services.interview_service.generate_questions",
        new_callable=AsyncMock,
        return_value={**MOCK_QUESTIONS_RESULT, "questions": [MOCK_QUESTIONS_RESULT["questions"][0]]},
    ):
        start_r = await client.post("/api/v1/interviews/start", json={
            "profile_id": profile_id,
            "target_role": "python_developer",
            "experience_level": "beginner",
            "question_type": "technical",
            "difficulty": "beginner",
            "num_questions": 1,
        })
    session_id = start_r.json()["session_id"]

    with patch(
        "app.services.interview_service.evaluate_answer",
        new_callable=AsyncMock,
        return_value=MOCK_EVAL_RESULT,
    ):
        # First answer
        r1 = await client.post(
            f"/api/v1/interviews/{session_id}/answer",
            json={"answer": "Lists are mutable."},
        )
        assert r1.status_code == 200

        # Second attempt — session already completed (all 1 questions answered)
        r2 = await client.post(
            f"/api/v1/interviews/{session_id}/answer",
            json={"answer": "Trying again."},
        )
        # Session is now completed or all questions answered
        assert r2.status_code in {400, 422}
