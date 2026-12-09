"""
Shared pytest fixtures.

IMPORTANT — test isolation for IBM credentials
----------------------------------------------
Tests must never make real IBM API calls regardless of what backend/.env
contains.  To guarantee this we:

1. Set AI_MOCK_MODE=true in the environment via monkeypatch before every test.

2. Clear lru_cache singletons (get_settings, get_granite_client,
   get_embedding_provider) before AND after the env override so a fresh
   mock-mode Settings object is created by the NEXT get_settings() call.

   This works because all service files (question_service, evaluation_service,
   roadmap_service, ai.py) call get_settings() at function-call time — there
   are NO module-level `settings = get_settings()` bindings in those files.
   The cache_clear() + monkeypatch.setenv() combination is therefore
   sufficient to redirect every subsequent call to a fresh mock Settings.

3. After the test, clear the caches again so the developer's live-mode .env
   is not permanently overridden for the rest of the process.

Tests that need to exercise live-mode behaviour should patch the Settings
object directly (see test_granite_client.py for examples).
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.main import app
from app.database import get_db
from app.models.base import Base


# In-memory SQLite for tests — isolated from development DB
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(
    bind=test_engine, class_=AsyncSession, expire_on_commit=False
)


def _clear_ai_caches() -> None:
    """
    Clear lru_cache singletons that hold live IBM credentials or clients.
    Must be called before and after every test that uses the app stack.
    """
    import app.config as _cfg
    _cfg.get_settings.cache_clear()

    try:
        import app.core.granite_client as _gc
        _gc.get_granite_client.cache_clear()
    except Exception:
        pass

    try:
        import app.ai.embeddings as _emb
        _emb.get_embedding_provider.cache_clear()
    except Exception:
        pass


@pytest.fixture(autouse=True)
def force_mock_mode(monkeypatch):
    """
    Force AI_MOCK_MODE=true for every test.

    autouse=True — applies automatically to ALL tests.

    Strategy:
      1. Clear all AI-related lru_caches (get_settings, get_granite_client,
         get_embedding_provider).
      2. Patch AI_MOCK_MODE=true into the process environment.
      3. Clear caches again so the next get_settings() call returns a fresh
         Settings(ai_mock_mode=True) rather than any cached live-mode object.

    Because every service calls get_settings() inside its functions (not at
    module import time), the patched value is guaranteed to be picked up.

    Tests that need live-mode behaviour must patch Settings directly.
    """
    # Step 1 — flush any cached live-mode Settings
    _clear_ai_caches()

    # Step 2 — override env
    monkeypatch.setenv("AI_MOCK_MODE", "true")

    # Step 3 — flush again so next get_settings() reads the patched env
    _clear_ai_caches()

    yield

    # Teardown — restore caches so the developer's live .env is not poisoned
    # for any code that runs after the test suite
    _clear_ai_caches()


@pytest_asyncio.fixture(scope="function")
async def db_session():
    """Fresh in-memory database per test function."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with TestSessionLocal() as session:
        yield session
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession):
    """AsyncClient wired to the test DB session."""
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac
    app.dependency_overrides.clear()
