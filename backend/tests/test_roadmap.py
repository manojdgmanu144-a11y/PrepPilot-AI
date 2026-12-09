"""
Phase 6 — Roadmap API tests.

Tests roadmap generation (mock mode), retrieval, and progress updates.
Creates real in-memory DB records where needed.
"""
from __future__ import annotations
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.main import app
from app.database import get_db
from app.models.base import Base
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


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _seed_user(db: AsyncSession, email: str = "roadmap@test.com") -> User:
    user = User(
        name="Roadmap Test",
        email=email,
        experience_level=ExperienceLevel.BEGINNER,
        target_role=TargetRole.PYTHON_DEVELOPER,
        skills="Python|FastAPI",
        programming_languages="Python",
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


# ══════════════════════════════════════════════════════════════════════════════
#  1. GET /roadmap — empty state
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_get_roadmap_empty(client: AsyncClient, db_session: AsyncSession):
    """GET /roadmap returns empty items list for a user with no roadmap."""
    user = await _seed_user(db_session)
    await db_session.commit()

    r = await client.get(f"/api/v1/roadmap?user_id={user.id}")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["items"] == []
    assert body["total_count"] == 0
    assert body["completed_count"] == 0


# ══════════════════════════════════════════════════════════════════════════════
#  2. POST /roadmap/generate — mock mode
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_generate_roadmap_creates_items(client: AsyncClient, db_session: AsyncSession):
    """POST /roadmap/generate creates roadmap items (mock mode)."""
    user = await _seed_user(db_session, "gen@test.com")
    await db_session.commit()

    r = await client.post(f"/api/v1/roadmap/generate?user_id={user.id}")
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["total_count"] > 0
    assert len(body["items"]) == body["total_count"]
    assert body["mock_mode"] is True
    assert body["mock_disclaimer"] is not None
    assert "mock" in body["mock_disclaimer"].lower()


@pytest.mark.asyncio
async def test_generate_roadmap_items_have_required_fields(
    client: AsyncClient, db_session: AsyncSession
):
    """Each generated roadmap item has all required fields."""
    user = await _seed_user(db_session, "gen_fields@test.com")
    await db_session.commit()

    r = await client.post(f"/api/v1/roadmap/generate?user_id={user.id}")
    assert r.status_code == 201, r.text
    items = r.json()["items"]
    assert len(items) > 0

    item = items[0]
    assert "id" in item
    assert "topic" in item
    assert "description" in item
    assert "priority" in item
    assert item["priority"] in {"high", "medium", "low"}
    assert "status" in item
    assert item["status"] == "pending"
    assert "learning_objectives" in item
    assert isinstance(item["learning_objectives"], list)
    assert "practice_questions" in item
    assert isinstance(item["practice_questions"], list)


@pytest.mark.asyncio
async def test_generate_roadmap_clears_existing(client: AsyncClient, db_session: AsyncSession):
    """Regenerating replaces the previous roadmap (no duplicates)."""
    user = await _seed_user(db_session, "gen_clear@test.com")
    await db_session.commit()

    r1 = await client.post(f"/api/v1/roadmap/generate?user_id={user.id}")
    count1 = r1.json()["total_count"]

    r2 = await client.post(f"/api/v1/roadmap/generate?user_id={user.id}")
    count2 = r2.json()["total_count"]

    # Regenerating should produce the same number, not accumulate
    assert count2 == count1

    # Verify GET also returns that count
    r3 = await client.get(f"/api/v1/roadmap?user_id={user.id}")
    assert r3.json()["total_count"] == count2


# ══════════════════════════════════════════════════════════════════════════════
#  3. GET /roadmap — after generation
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_get_roadmap_after_generate(client: AsyncClient, db_session: AsyncSession):
    """GET /roadmap returns saved items after generation."""
    user = await _seed_user(db_session, "get_after@test.com")
    await db_session.commit()

    gen_r = await client.post(f"/api/v1/roadmap/generate?user_id={user.id}")
    generated_count = gen_r.json()["total_count"]

    get_r = await client.get(f"/api/v1/roadmap?user_id={user.id}")
    assert get_r.status_code == 200, get_r.text
    assert get_r.json()["total_count"] == generated_count
    assert len(get_r.json()["items"]) == generated_count


# ══════════════════════════════════════════════════════════════════════════════
#  4. PATCH /roadmap/{item_id}/progress
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_update_progress_valid(client: AsyncClient, db_session: AsyncSession):
    """PATCH /roadmap/{id}/progress updates the item status."""
    user = await _seed_user(db_session, "prog@test.com")
    await db_session.commit()

    gen_r = await client.post(f"/api/v1/roadmap/generate?user_id={user.id}")
    item_id = gen_r.json()["items"][0]["id"]

    r = await client.patch(
        f"/api/v1/roadmap/{item_id}/progress",
        json={"status": "in_progress"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["id"] == item_id
    assert body["status"] == "in_progress"
    assert "updated_at" in body


@pytest.mark.asyncio
async def test_update_progress_to_completed(client: AsyncClient, db_session: AsyncSession):
    """Marking an item completed is reflected in completed_count."""
    user = await _seed_user(db_session, "prog_done@test.com")
    await db_session.commit()

    gen_r = await client.post(f"/api/v1/roadmap/generate?user_id={user.id}")
    item_id = gen_r.json()["items"][0]["id"]

    await client.patch(
        f"/api/v1/roadmap/{item_id}/progress",
        json={"status": "completed"},
    )

    get_r = await client.get(f"/api/v1/roadmap?user_id={user.id}")
    assert get_r.json()["completed_count"] == 1


@pytest.mark.asyncio
async def test_update_progress_not_found(client: AsyncClient, db_session: AsyncSession):
    """PATCH on non-existent item returns 404."""
    r = await client.patch(
        "/api/v1/roadmap/9999/progress",
        json={"status": "completed"},
    )
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_update_progress_invalid_status(client: AsyncClient, db_session: AsyncSession):
    """PATCH with invalid status value returns 422."""
    user = await _seed_user(db_session, "prog_inv@test.com")
    await db_session.commit()

    gen_r = await client.post(f"/api/v1/roadmap/generate?user_id={user.id}")
    item_id = gen_r.json()["items"][0]["id"]

    r = await client.patch(
        f"/api/v1/roadmap/{item_id}/progress",
        json={"status": "done"},  # invalid value
    )
    assert r.status_code == 422


# ══════════════════════════════════════════════════════════════════════════════
#  5. Validation
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_get_roadmap_missing_user_id(client: AsyncClient):
    """GET /roadmap without user_id returns 422."""
    r = await client.get("/api/v1/roadmap")
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_generate_roadmap_invalid_user_id(client: AsyncClient):
    """POST /roadmap/generate with user_id=0 returns 422."""
    r = await client.post("/api/v1/roadmap/generate?user_id=0")
    assert r.status_code == 422
