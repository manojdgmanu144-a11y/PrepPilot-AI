"""
Phase 6 — Analytics API tests.

Creates real in-memory DB records (sessions + evaluations) and asserts that
analytics endpoints compute correct values from them. No statistics are hardcoded.
"""
from __future__ import annotations
import json
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.main import app
from app.database import get_db
from app.models.base import Base
from app.models.session import InterviewSession, SessionStatus
from app.models.evaluation import Evaluation
from app.models.user import User, ExperienceLevel, TargetRole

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


# ── DB seeding helpers ────────────────────────────────────────────────────────

async def _seed_user(db: AsyncSession, email: str = "analytics@test.com") -> User:
    user = User(
        name="Analytics Test",
        email=email,
        experience_level=ExperienceLevel.INTERMEDIATE,
        target_role=TargetRole.PYTHON_DEVELOPER,
        skills="Python|FastAPI",
        programming_languages="Python|SQL",
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


async def _seed_session(
    db: AsyncSession,
    user_id: int,
    *,
    status: SessionStatus = SessionStatus.COMPLETED,
    average_score: float | None = 7.5,
    question_type: str = "technical",
    difficulty: str = "beginner",
    target_role: str = "python_developer",
    total_questions: int = 3,
    answered_questions: int = 3,
) -> InterviewSession:
    s = InterviewSession(
        user_id=user_id,
        target_role=target_role,
        experience_level="intermediate",
        question_type=question_type,
        difficulty=difficulty,
        status=status,
        total_questions=total_questions,
        answered_questions=answered_questions,
        current_question_index=answered_questions,
        average_score=average_score,
    )
    db.add(s)
    await db.flush()
    await db.refresh(s)
    return s


async def _seed_evaluation(
    db: AsyncSession,
    session_id: int,
    *,
    overall_score: float = 7.5,
    topic: str = "Python basics",
    missing_concepts: list[str] | None = None,
) -> Evaluation:
    e = Evaluation(
        session_id=session_id,
        question_text="What is a decorator?",
        candidate_answer="A decorator wraps a function.",
        overall_score=overall_score,
        score_technical=overall_score,
        score_relevance=overall_score,
        score_understanding=overall_score,
        score_completeness=overall_score,
        score_communication=overall_score,
        topic=topic,
        strengths=json.dumps(["Clear explanation"]),
        weaknesses=json.dumps(["Missing depth"]),
        missing_concepts=json.dumps(missing_concepts or ["time complexity"]),
        verdict="good",
    )
    db.add(e)
    await db.flush()
    await db.refresh(e)
    return e


# ══════════════════════════════════════════════════════════════════════════════
#  1. Dashboard stats
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_dashboard_no_sessions(client: AsyncClient, db_session: AsyncSession):
    """Dashboard for a fresh user with no sessions returns zeros."""
    user = await _seed_user(db_session)
    await db_session.commit()

    r = await client.get(f"/api/v1/analytics/dashboard?user_id={user.id}")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total_sessions"] == 0
    assert body["completed_sessions"] == 0
    assert body["total_questions_answered"] == 0
    assert body["average_score"] is None
    assert body["recent_sessions"] == []


@pytest.mark.asyncio
async def test_dashboard_computes_from_real_records(client: AsyncClient, db_session: AsyncSession):
    """Dashboard stats are computed correctly from seeded sessions."""
    user = await _seed_user(db_session, "dash@test.com")
    s1 = await _seed_session(db_session, user.id, average_score=8.0, answered_questions=3)
    s2 = await _seed_session(db_session, user.id, average_score=6.0, answered_questions=2)
    # In-progress session — should NOT count toward completed or score
    await _seed_session(
        db_session, user.id,
        status=SessionStatus.IN_PROGRESS,
        average_score=None,
        answered_questions=1,
    )
    await db_session.commit()

    r = await client.get(f"/api/v1/analytics/dashboard?user_id={user.id}")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total_sessions"] == 3
    assert body["completed_sessions"] == 2
    assert body["total_questions_answered"] == 6   # 3+2+1
    # Average score of completed sessions: (8.0 + 6.0) / 2 = 7.0
    assert abs(body["average_score"] - 7.0) < 0.01
    assert body["best_score"] == 8.0
    assert len(body["recent_sessions"]) <= 5


@pytest.mark.asyncio
async def test_dashboard_category_breakdown(client: AsyncClient, db_session: AsyncSession):
    """Category breakdown counts answered questions per type."""
    user = await _seed_user(db_session, "catbreak@test.com")
    await _seed_session(db_session, user.id, question_type="technical", answered_questions=4)
    await _seed_session(db_session, user.id, question_type="behavioural", answered_questions=2)
    await db_session.commit()

    r = await client.get(f"/api/v1/analytics/dashboard?user_id={user.id}")
    assert r.status_code == 200, r.text
    body = r.json()
    breakdown = body["category_breakdown"]
    assert breakdown.get("technical", 0) == 4
    assert breakdown.get("behavioural", 0) == 2


# ══════════════════════════════════════════════════════════════════════════════
#  2. Performance data
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_performance_empty_for_new_user(client: AsyncClient, db_session: AsyncSession):
    """Performance data is empty lists for user with no sessions."""
    user = await _seed_user(db_session, "perf_new@test.com")
    await db_session.commit()

    r = await client.get(f"/api/v1/analytics/performance?user_id={user.id}")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["scores_over_time"] == []
    assert body["category_performance"] == []
    assert body["difficulty_performance"] == []
    assert body["topic_performance"] == []


@pytest.mark.asyncio
async def test_performance_scores_over_time(client: AsyncClient, db_session: AsyncSession):
    """Scores over time reflects completed sessions in chronological order."""
    user = await _seed_user(db_session, "perf_time@test.com")
    s1 = await _seed_session(db_session, user.id, average_score=6.0)
    s2 = await _seed_session(db_session, user.id, average_score=8.5)
    # In-progress session should NOT appear in scores_over_time
    await _seed_session(
        db_session, user.id,
        status=SessionStatus.IN_PROGRESS, average_score=None,
    )
    await db_session.commit()

    r = await client.get(f"/api/v1/analytics/performance?user_id={user.id}")
    assert r.status_code == 200, r.text
    body = r.json()
    sot = body["scores_over_time"]
    assert len(sot) == 2
    scores = [p["average_score"] for p in sot]
    assert 6.0 in scores
    assert 8.5 in scores


@pytest.mark.asyncio
async def test_performance_topic_data_from_evaluations(client: AsyncClient, db_session: AsyncSession):
    """Topic performance is built from real evaluation records."""
    user = await _seed_user(db_session, "perf_topic@test.com")
    s = await _seed_session(db_session, user.id, average_score=7.0)
    await _seed_evaluation(db_session, s.id, overall_score=9.0, topic="Concurrency")
    await _seed_evaluation(db_session, s.id, overall_score=5.0, topic="Concurrency")
    await db_session.commit()

    r = await client.get(f"/api/v1/analytics/performance?user_id={user.id}")
    assert r.status_code == 200, r.text
    body = r.json()
    topics = {t["topic"]: t for t in body["topic_performance"]}
    assert "Concurrency" in topics
    # avg of [9.0, 5.0] = 7.0
    assert abs(topics["Concurrency"]["avg_score"] - 7.0) < 0.01
    assert topics["Concurrency"]["count"] == 2


# ══════════════════════════════════════════════════════════════════════════════
#  3. Skill gaps
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_skill_gaps_no_data(client: AsyncClient, db_session: AsyncSession):
    """Skill gap returns empty lists when user has no sessions."""
    user = await _seed_user(db_session, "gaps_empty@test.com")
    await db_session.commit()

    r = await client.get(f"/api/v1/analytics/skill-gaps?user_id={user.id}")
    assert r.status_code == 200, r.text
    body = r.json()
    assert isinstance(body["strong_skills"], list)
    assert isinstance(body["weak_skills"], list)
    assert isinstance(body["missing_concepts"], list)
    assert isinstance(body["weak_topics"], list)
    assert body["target_role"] == "python_developer"


@pytest.mark.asyncio
async def test_skill_gaps_identifies_weak_topics(client: AsyncClient, db_session: AsyncSession):
    """Topics with average score < 6.5 are identified as weak."""
    user = await _seed_user(db_session, "gaps_weak@test.com")
    s = await _seed_session(db_session, user.id, average_score=5.0)
    # Two evaluations on a topic with low scores → weak topic
    await _seed_evaluation(db_session, s.id, overall_score=4.0, topic="Memory Management")
    await _seed_evaluation(db_session, s.id, overall_score=5.0, topic="Memory Management")
    await db_session.commit()

    r = await client.get(f"/api/v1/analytics/skill-gaps?user_id={user.id}")
    assert r.status_code == 200, r.text
    body = r.json()
    weak_topic_names = [wt["topic"] for wt in body["weak_topics"]]
    assert "Memory Management" in weak_topic_names


@pytest.mark.asyncio
async def test_skill_gaps_missing_concepts_aggregated(client: AsyncClient, db_session: AsyncSession):
    """Missing concepts from evaluations are surfaced in the gap analysis."""
    user = await _seed_user(db_session, "gaps_missing@test.com")
    s = await _seed_session(db_session, user.id)
    await _seed_evaluation(
        db_session, s.id,
        missing_concepts=["time complexity", "space complexity"]
    )
    await db_session.commit()

    r = await client.get(f"/api/v1/analytics/skill-gaps?user_id={user.id}")
    assert r.status_code == 200, r.text
    body = r.json()
    # missing concepts or weak skills should include concepts from evaluations
    all_gaps = body["missing_concepts"] + body["weak_skills"]
    assert any("complexity" in g.lower() for g in all_gaps)


# ══════════════════════════════════════════════════════════════════════════════
#  4. Interview history
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_history_empty_for_new_user(client: AsyncClient, db_session: AsyncSession):
    """History is empty for a user with no sessions."""
    user = await _seed_user(db_session, "hist_new@test.com")
    await db_session.commit()

    r = await client.get(f"/api/v1/analytics/history?user_id={user.id}")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["sessions"] == []
    assert body["total_count"] == 0


@pytest.mark.asyncio
async def test_history_returns_all_sessions(client: AsyncClient, db_session: AsyncSession):
    """History returns all sessions regardless of status."""
    user = await _seed_user(db_session, "hist_all@test.com")
    await _seed_session(db_session, user.id, status=SessionStatus.COMPLETED)
    await _seed_session(db_session, user.id, status=SessionStatus.ABANDONED, average_score=None)
    await _seed_session(db_session, user.id, status=SessionStatus.IN_PROGRESS, average_score=None)
    await db_session.commit()

    r = await client.get(f"/api/v1/analytics/history?user_id={user.id}")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total_count"] == 3
    assert len(body["sessions"]) == 3


@pytest.mark.asyncio
async def test_history_contains_expected_fields(client: AsyncClient, db_session: AsyncSession):
    """Each history item contains the required fields."""
    user = await _seed_user(db_session, "hist_fields@test.com")
    await _seed_session(db_session, user.id, average_score=8.2, difficulty="intermediate")
    await db_session.commit()

    r = await client.get(f"/api/v1/analytics/history?user_id={user.id}")
    assert r.status_code == 200, r.text
    item = r.json()["sessions"][0]
    assert "session_id" in item
    assert "target_role" in item
    assert "experience_level" in item
    assert "average_score" in item
    assert "status" in item
    assert "created_at" in item
    assert abs(item["average_score"] - 8.2) < 0.01


# ══════════════════════════════════════════════════════════════════════════════
#  5. Validation
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_dashboard_missing_user_id_returns_422(client: AsyncClient):
    """Omitting user_id query param returns 422."""
    r = await client.get("/api/v1/analytics/dashboard")
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_dashboard_invalid_user_id_returns_422(client: AsyncClient):
    """user_id=0 fails Pydantic ge=1 validation."""
    r = await client.get("/api/v1/analytics/dashboard?user_id=0")
    assert r.status_code == 422
