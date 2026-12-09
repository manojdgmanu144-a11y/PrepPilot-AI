"""
Tests for GraniteClient and the IBM Granite integration layer.

These tests do NOT make real IBM API calls.  They verify:
  - GraniteClient raises correct exceptions for each failure scenario
  - generate_async() correctly propagates exceptions
  - The explicit timeout triggers GraniteTimeoutError
  - question_service and evaluation_service route correctly in both mock
    and live (credential-missing) mode
  - roadmap_service uses generate_async (not generate)
  - roadmap_service raises GraniteError in live mode instead of silently
    falling back to mock templates

No IBM credentials are created, stored, or used.
"""
from __future__ import annotations
import asyncio
import pytest
from unittest.mock import patch, MagicMock, AsyncMock

# ── 1. GraniteClient — credentials missing ────────────────────────────────────

def test_client_raises_auth_error_when_not_configured():
    """
    _get_model() must raise GraniteAuthError (not any other exception) when
    WATSONX_API_KEY and WATSONX_PROJECT_ID are absent.
    """
    from app.core.granite_client import GraniteClient, GraniteAuthError

    client = GraniteClient.__new__(GraniteClient)
    client._model = None
    client._model_id = "ibm/granite-4-h-small"
    client._time_limit_ms = 60_000

    mock_settings = MagicMock()
    mock_settings.watsonx_configured = False
    mock_settings.watsonx_api_key = ""
    mock_settings.watsonx_project_id = ""
    client._settings = mock_settings

    with pytest.raises(GraniteAuthError, match="credentials are not configured"):
        client._get_model()


# ── 2. GraniteClient — _generate_sync error classification ───────────────────

@pytest.mark.parametrize("error_msg,expected_exc_type", [
    ("429 Too Many Requests",   "GraniteRateLimitError"),
    ("rate limit exceeded",     "GraniteRateLimitError"),
    ("401 Unauthorized",        "GraniteAuthError"),
    ("403 Forbidden",           "GraniteAuthError"),
    ("unauthorized access",     "GraniteAuthError"),
    ("connection timed out",    "GraniteTimeoutError"),
    ("request timed out",       "GraniteTimeoutError"),
    ("some sdk internal error", "GraniteError"),
])
def test_generate_sync_classifies_exceptions(error_msg, expected_exc_type):
    """
    _generate_sync must translate SDK exceptions into typed GraniteErrors.
    """
    from app.core.granite_client import (
        GraniteClient, GraniteError,
        GraniteAuthError, GraniteRateLimitError, GraniteTimeoutError,
    )

    exc_map = {
        "GraniteError":         GraniteError,
        "GraniteAuthError":     GraniteAuthError,
        "GraniteRateLimitError":GraniteRateLimitError,
        "GraniteTimeoutError":  GraniteTimeoutError,
    }
    expected = exc_map[expected_exc_type]

    client = GraniteClient.__new__(GraniteClient)
    client._model = None
    client._model_id = "ibm/granite-4-h-small"
    client._time_limit_ms = 60_000
    mock_settings = MagicMock()
    mock_settings.watsonx_configured = True
    mock_settings.watsonx_api_key = "fake-key"
    mock_settings.watsonx_project_id = "fake-project"
    mock_settings.watsonx_url = "https://eu-gb.ml.cloud.ibm.com"
    client._settings = mock_settings

    mock_model = MagicMock()
    mock_model.generate.side_effect = Exception(error_msg)
    client._model = mock_model

    with pytest.raises(expected):
        client._generate_sync("test prompt")


# ── 3. GraniteClient — empty response handling ────────────────────────────────

def test_generate_sync_raises_on_empty_results():
    """GraniteError is raised when results list is empty."""
    from app.core.granite_client import GraniteClient, GraniteError

    client = GraniteClient.__new__(GraniteClient)
    client._model = MagicMock()
    client._model.generate.return_value = {"results": []}
    client._model_id = "ibm/granite-4-h-small"
    client._time_limit_ms = 60_000
    client._settings = MagicMock(watsonx_configured=True)

    with pytest.raises(GraniteError, match="empty results list"):
        client._generate_sync("test prompt")


def test_generate_sync_raises_on_empty_text():
    """GraniteError is raised when generated_text is an empty string."""
    from app.core.granite_client import GraniteClient, GraniteError

    client = GraniteClient.__new__(GraniteClient)
    client._model = MagicMock()
    client._model.generate.return_value = {"results": [{"generated_text": "   "}]}
    client._model_id = "ibm/granite-4-h-small"
    client._time_limit_ms = 60_000
    client._settings = MagicMock(watsonx_configured=True)

    with pytest.raises(GraniteError, match="empty generated_text"):
        client._generate_sync("test prompt")


# ── 4. GraniteClient — successful mock response ───────────────────────────────

def test_generate_sync_returns_text_on_success():
    """_generate_sync returns stripped text when SDK responds normally."""
    from app.core.granite_client import GraniteClient

    client = GraniteClient.__new__(GraniteClient)
    client._model = MagicMock()
    client._model.generate.return_value = {
        "results": [{"generated_text": '  [{"question": "test?"}]  '}]
    }
    client._model_id = "ibm/granite-4-h-small"
    client._time_limit_ms = 60_000
    client._settings = MagicMock(watsonx_configured=True)

    result = client._generate_sync("test prompt")
    assert result == '[{"question": "test?"}]'


# ── 5. GraniteClient — asyncio timeout triggers GraniteTimeoutError ───────────

@pytest.mark.asyncio
async def test_generate_async_timeout_raises_granite_timeout_error():
    """
    When asyncio.wait_for fires, generate_async must raise GraniteTimeoutError
    (not asyncio.TimeoutError).
    """
    from app.core.granite_client import GraniteClient, GraniteTimeoutError

    client = GraniteClient.__new__(GraniteClient)
    client._model_id = "ibm/granite-4-h-small"
    client._time_limit_ms = 60_000
    client._settings = MagicMock(watsonx_configured=True)

    # Simulate a sync call that sleeps longer than the timeout
    async def _slow(*_args, **_kwargs):
        raise asyncio.TimeoutError()

    with patch("asyncio.wait_for", side_effect=asyncio.TimeoutError()):
        with pytest.raises(GraniteTimeoutError, match="timed out"):
            await client.generate_async("test prompt")


# ── 6. GraniteClient — params and TIME_LIMIT ─────────────────────────────────

def test_roadmap_params_has_1200_max_tokens():
    """ROADMAP_PARAMS must have max_new_tokens=1200."""
    from app.core.granite_client import ROADMAP_PARAMS
    assert ROADMAP_PARAMS["max_new_tokens"] == 1200


def test_all_param_dicts_have_time_limit():
    """DEFAULT_PARAMS, EVAL_PARAMS and ROADMAP_PARAMS must include time_limit."""
    from app.core.granite_client import DEFAULT_PARAMS, EVAL_PARAMS, ROADMAP_PARAMS
    for name, params in [
        ("DEFAULT_PARAMS", DEFAULT_PARAMS),
        ("EVAL_PARAMS", EVAL_PARAMS),
        ("ROADMAP_PARAMS", ROADMAP_PARAMS),
    ]:
        assert "time_limit" in params, f"{name} is missing time_limit key"
        assert params["time_limit"] > 0, f"{name}.time_limit must be positive"


def test_generate_sync_injects_time_limit():
    """
    _generate_sync must pass effective_params (with time_limit) to model.generate,
    not the raw None/default params.
    """
    from app.core.granite_client import GraniteClient

    client = GraniteClient.__new__(GraniteClient)
    client._time_limit_ms = 45_000
    client._model_id = "ibm/granite-4-h-small"
    client._settings = MagicMock(watsonx_configured=True)

    captured = {}
    mock_model = MagicMock()

    def _capture_generate(prompt, params):
        captured["params"] = params
        return {"results": [{"generated_text": "ok"}]}

    mock_model.generate.side_effect = _capture_generate
    client._model = mock_model

    result = client._generate_sync("test prompt")

    assert result == "ok"
    assert "time_limit" in captured["params"]
    assert captured["params"]["time_limit"] == 45_000


# ── 7. question_service — mock mode ──────────────────────────────────────────

@pytest.mark.asyncio
async def test_question_service_returns_mock_in_mock_mode():
    """
    When AI_MOCK_MODE=true, generate_questions returns mock_mode=True
    and never calls GraniteClient.
    """
    from app.services.question_service import generate_questions

    mock_settings = MagicMock()
    mock_settings.ai_mock_mode = True
    mock_settings.granite_model_id = None

    with patch("app.services.question_service.get_settings", return_value=mock_settings):
        result = await generate_questions(
            target_role="python_developer",
            experience_level="beginner",
            question_type="technical",
            skills=["Python"],
            num_questions=3,
        )

    assert result["mock_mode"] is True
    assert result["model_id"] is None
    assert len(result["questions"]) == 3


# ── 8. question_service — live mode without credentials ──────────────────────

@pytest.mark.asyncio
async def test_question_service_raises_in_live_mode_without_credentials():
    """
    When AI_MOCK_MODE=false and credentials are absent, generate_questions
    must raise GraniteAuthError — it must not silently return mock data.

    get_granite_client is imported lazily inside the live code path, so we
    patch it at its definition site (app.core.granite_client).
    """
    from app.services.question_service import generate_questions
    from app.core.granite_client import GraniteAuthError

    mock_settings = MagicMock()
    mock_settings.ai_mock_mode = False
    mock_settings.granite_model_id = "ibm/granite-4-h-small"

    mock_client = MagicMock()
    mock_client.generate_async = AsyncMock(
        side_effect=GraniteAuthError("credentials are not configured")
    )

    # Patch get_settings in the service's own namespace (not app.config) so the
    # already-imported reference in question_service.py is replaced.
    # Also stub out retrieve_context so RAG doesn't attempt ChromaDB I/O.
    with patch("app.services.question_service.get_settings", return_value=mock_settings):
        with patch(
            "app.core.granite_client.get_granite_client",
            return_value=mock_client,
        ):
            with patch(
                "app.services.rag_service.retrieve_context",
                new_callable=AsyncMock,
                return_value={
                    "context_text": "",
                    "sources": [],
                    "retrieval_grounded": False,
                    "chunks_used": 0,
                    "chunks_retrieved": 0,
                    "embedding_provider": "local",
                },
            ):
                with pytest.raises(GraniteAuthError):
                    await generate_questions(
                        target_role="python_developer",
                        experience_level="beginner",
                        question_type="technical",
                        skills=["Python"],
                        num_questions=3,
                    )


# ── 9. evaluation_service — mock mode ────────────────────────────────────────

@pytest.mark.asyncio
async def test_evaluation_service_returns_mock_in_mock_mode():
    """
    When AI_MOCK_MODE=true, evaluate_answer returns mock_mode=True.
    """
    from app.services.evaluation_service import evaluate_answer

    mock_settings = MagicMock()
    mock_settings.ai_mock_mode = True
    mock_settings.granite_model_id = None

    with patch("app.services.evaluation_service.get_settings", return_value=mock_settings):
        result = await evaluate_answer(
            question="What is a list?",
            candidate_answer="A list is a mutable sequence.",
            question_type="technical",
            experience_level="beginner",
            target_role="python_developer",
        )

    assert result["mock_mode"] is True
    assert result["model_id"] is None
    assert "overall_score" in result
    assert "verdict" in result


# ── 10. evaluation_service — Granite error in live mode ──────────────────────

@pytest.mark.asyncio
async def test_evaluation_service_raises_on_granite_failure():
    """
    When AI_MOCK_MODE=false and Granite fails, evaluate_answer must raise
    GraniteError — not silently return mock data.

    get_granite_client is imported lazily, so patch at definition site.
    """
    from app.services.evaluation_service import evaluate_answer
    from app.core.granite_client import GraniteError

    mock_settings = MagicMock()
    mock_settings.ai_mock_mode = False
    mock_settings.granite_model_id = "ibm/granite-4-h-small"

    mock_client = MagicMock()
    mock_client.generate_async = AsyncMock(
        side_effect=GraniteError("Granite generation failed: ConnectionError")
    )

    # Patch get_settings in the service's own namespace so the already-imported
    # reference in evaluation_service.py is replaced.
    with patch("app.services.evaluation_service.get_settings", return_value=mock_settings):
        with patch(
            "app.core.granite_client.get_granite_client",
            return_value=mock_client,
        ):
            with pytest.raises(GraniteError):
                await evaluate_answer(
                    question="What is a list?",
                    candidate_answer="It stores data.",
                    question_type="technical",
                    experience_level="beginner",
                    target_role="python_developer",
                )


# ── 11. roadmap_service — uses generate_async, not generate ──────────────────

@pytest.mark.asyncio
async def test_roadmap_service_calls_generate_async_not_generate():
    """
    _generate_with_granite must call client.generate_async(), never
    client.generate() (which does not exist on GraniteClient).

    get_granite_client is imported lazily inside _generate_with_granite,
    so we patch it at app.core.granite_client.
    """
    from app.services.roadmap_service import _generate_with_granite

    mock_skill_gaps = MagicMock()
    mock_skill_gaps.weak_skills = ["algorithms"]
    mock_skill_gaps.missing_concepts = ["Big-O notation"]
    mock_skill_gaps.weak_topics = []
    mock_skill_gaps.target_role = "python_developer"

    valid_response = (
        '[{"topic":"Algorithms","description":"Study sorting.","priority":"high",'
        '"learning_objectives":["Understand Big-O"],"practice_questions":["What is quicksort?"]}]'
    )
    mock_client = MagicMock()
    mock_client.generate_async = AsyncMock(return_value=valid_response)
    # generate() must NOT exist — will raise AttributeError if called
    del mock_client.generate

    with patch(
        "app.core.granite_client.get_granite_client",
        return_value=mock_client,
    ):
        result = await _generate_with_granite(user_id=1, skill_gaps=mock_skill_gaps)

    mock_client.generate_async.assert_called_once()
    assert len(result) == 1
    assert result[0]["topic"] == "Algorithms"


# ── 12. roadmap_service — raises GraniteError on live failure ─────────────────

@pytest.mark.asyncio
async def test_roadmap_service_raises_granite_error_in_live_mode():
    """
    When AI_MOCK_MODE=false and Granite raises, _generate_with_granite must
    propagate GraniteError — not silently return mock templates.

    get_granite_client is imported lazily, so patch at definition site.
    """
    from app.services.roadmap_service import _generate_with_granite
    from app.core.granite_client import GraniteError

    mock_skill_gaps = MagicMock()
    mock_skill_gaps.weak_skills = []
    mock_skill_gaps.missing_concepts = []
    mock_skill_gaps.weak_topics = []
    mock_skill_gaps.target_role = "python_developer"

    mock_client = MagicMock()
    mock_client.generate_async = AsyncMock(
        side_effect=GraniteError("Granite generation failed: ConnectionError")
    )

    with patch(
        "app.core.granite_client.get_granite_client",
        return_value=mock_client,
    ):
        with pytest.raises(GraniteError):
            await _generate_with_granite(user_id=1, skill_gaps=mock_skill_gaps)


# ── 13. roadmap_service — mock mode remains functional ───────────────────────

@pytest.mark.asyncio
async def test_roadmap_mock_mode_does_not_call_granite(db_session):
    """
    When AI_MOCK_MODE=true, generate_roadmap must NOT call GraniteClient at all.
    """
    from app.services.roadmap_service import generate_roadmap
    from app.models.user import User, ExperienceLevel, TargetRole

    # Seed a user
    user = User(
        name="Mock Test",
        email="mocktest_granite@test.com",
        experience_level=ExperienceLevel.BEGINNER,
        target_role=TargetRole.PYTHON_DEVELOPER,
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)

    mock_settings = MagicMock()
    mock_settings.ai_mock_mode = True

    with patch("app.services.roadmap_service.get_settings", return_value=mock_settings):
        with patch(
            "app.services.roadmap_service._generate_with_granite"
        ) as mock_gen:
            response = await generate_roadmap(db_session, user.id)

    # _generate_with_granite must NEVER be called in mock mode
    mock_gen.assert_not_called()
    assert response.mock_mode is True
    assert response.mock_disclaimer is not None
    assert len(response.items) > 0


# ══════════════════════════════════════════════════════════════════════════════
#  New tests: _classify_init_error, _check_model_available, validate=False path
# ══════════════════════════════════════════════════════════════════════════════

# ── 14. _classify_init_error — URL error ──────────────────────────────────────

def test_classify_init_error_url_invalid():
    """
    _classify_init_error must surface a URL-specific message when the SDK
    reports an invalid URL, not a generic type-name-only message.
    """
    from app.core.granite_client import GraniteClient, GraniteError

    client = GraniteClient.__new__(GraniteClient)
    client._model_id = "ibm/granite-4-h-small"
    client._time_limit_ms = 60_000

    mock_settings = MagicMock()
    mock_settings.watsonx_api_key = "fake-key-xxxxxxxx"
    mock_settings.watsonx_project_id = "fake-proj-xxxxxxxx"
    mock_settings.watsonx_url = "https://bad.url.example.com"

    exc = Exception("invalid_cloud_scenario_url: The URL provided is not valid")
    with pytest.raises(GraniteError, match="URL is invalid or unrecognised"):
        client._classify_init_error(exc, mock_settings)


# ── 15. _classify_init_error — auth error ─────────────────────────────────────

def test_classify_init_error_auth_failure():
    """
    _classify_init_error must raise GraniteAuthError for 401 / apikey messages.
    """
    from app.core.granite_client import GraniteClient, GraniteAuthError

    client = GraniteClient.__new__(GraniteClient)
    client._model_id = "ibm/granite-4-h-small"
    client._time_limit_ms = 60_000

    mock_settings = MagicMock()
    mock_settings.watsonx_api_key = "fake-key-xxxxxxxx"
    mock_settings.watsonx_project_id = "fake-proj-xxxxxxxx"
    mock_settings.watsonx_url = "https://eu-gb.ml.cloud.ibm.com"

    exc = Exception("401 Unauthorized: apikey_not_provided")
    with pytest.raises(GraniteAuthError, match="authentication failed"):
        client._classify_init_error(exc, mock_settings)


# ── 16. _classify_init_error — generic error preserves message ────────────────

def test_classify_init_error_generic_includes_safe_message():
    """
    _classify_init_error must include the sanitised error message in the
    raised GraniteError for generic errors (not just the type name).
    """
    from app.core.granite_client import GraniteClient, GraniteError

    client = GraniteClient.__new__(GraniteClient)
    client._model_id = "ibm/granite-4-h-small"
    client._time_limit_ms = 60_000

    mock_settings = MagicMock()
    mock_settings.watsonx_api_key = "fake-key-xxxxxxxx"
    mock_settings.watsonx_project_id = "fake-proj-xxxxxxxx"
    mock_settings.watsonx_url = "https://eu-gb.ml.cloud.ibm.com"

    exc = Exception("Connection refused by remote host")
    with pytest.raises(GraniteError) as exc_info:
        client._classify_init_error(exc, mock_settings)

    # Must NOT be the old "type name only" message
    assert "WMLClientError" not in str(exc_info.value) or "Connection refused" in str(exc_info.value)
    # Must contain the actual error text
    assert "Connection refused" in str(exc_info.value)


# ── 17. _classify_init_error — secrets are redacted ──────────────────────────

def test_classify_init_error_redacts_secrets(caplog):
    """
    _classify_init_error must NOT include WATSONX_API_KEY or WATSONX_PROJECT_ID
    values in logged output or in the raised exception message.
    """
    import logging
    from app.core.granite_client import GraniteClient, GraniteError

    client = GraniteClient.__new__(GraniteClient)
    client._model_id = "ibm/granite-4-h-small"
    client._time_limit_ms = 60_000

    real_key = "SECRETKEYVALUE12345"
    real_project = "PROJECTIDVALUE12345"

    mock_settings = MagicMock()
    mock_settings.watsonx_api_key = real_key
    mock_settings.watsonx_project_id = real_project
    mock_settings.watsonx_url = "https://eu-gb.ml.cloud.ibm.com"

    # Embed the secret in the error message (worst-case scenario)
    exc = Exception(f"Some error involving key={real_key} and project={real_project}")

    with caplog.at_level(logging.ERROR, logger="app.core.granite_client"):
        with pytest.raises(GraniteError) as exc_info:
            client._classify_init_error(exc, mock_settings)

    # Raised exception must not contain raw secret values
    raised_msg = str(exc_info.value)
    assert real_key not in raised_msg, "API key leaked in exception message"
    assert real_project not in raised_msg, "Project ID leaked in exception message"

    # Log output must not contain raw secret values
    for record in caplog.records:
        assert real_key not in record.getMessage(), "API key leaked in log"
        assert real_project not in record.getMessage(), "Project ID leaked in log"


# ── 18. _check_model_available — model present ────────────────────────────────

def test_check_model_available_passes_when_model_in_list():
    """
    _check_model_available must not raise when the model ID is in the
    available list returned by get_model_specs().
    """
    from app.core.granite_client import GraniteClient

    client = GraniteClient.__new__(GraniteClient)
    client._model_id = "ibm/granite-4-h-small"
    client._time_limit_ms = 60_000
    client._settings = MagicMock(
        watsonx_api_key="fake-key-xxxxxxxx",
        watsonx_project_id="fake-proj-xxxxxxxx",
    )

    mock_model = MagicMock()
    mock_model._client.foundation_models.get_model_specs.return_value = {
        "resources": [
            {"model_id": "ibm/granite-4-h-small"},
            {"model_id": "meta-llama/llama-3-3-70b-instruct"},
        ]
    }
    client._model = mock_model

    # Should complete without raising
    client._check_model_available()


# ── 19. _check_model_available — model absent → clear error ──────────────────

def test_check_model_available_raises_clear_error_when_absent():
    """
    _check_model_available must raise GraniteError with a message that:
    - Names the missing model ID
    - Lists the available models
    - Gives an actionable hint about enabling Granite
    - Does NOT just say 'WMLClientError'
    """
    from app.core.granite_client import GraniteClient, GraniteError

    client = GraniteClient.__new__(GraniteClient)
    client._model_id = "ibm/granite-4-h-small"
    client._time_limit_ms = 60_000
    client._settings = MagicMock(
        watsonx_api_key="fake-key-xxxxxxxx",
        watsonx_project_id="fake-proj-xxxxxxxx",
    )

    mock_model = MagicMock()
    mock_model._client.foundation_models.get_model_specs.return_value = {
        "resources": [
            {"model_id": "meta-llama/llama-3-3-70b-instruct"},
            {"model_id": "mistralai/mistral-small-3-1-24b-instruct-2503"},
        ]
    }
    client._model = mock_model

    with pytest.raises(GraniteError) as exc_info:
        client._check_model_available()

    msg = str(exc_info.value)
    assert "ibm/granite-4-h-small" in msg, "Error must name the missing model"
    assert "meta-llama" in msg or "mistralai" in msg, "Error must list available models"
    assert "not available" in msg.lower() or "not supported" in msg.lower()
    # Must include actionable guidance about Granite not being in the project
    assert "granite" in msg.lower()
    # client._model must be cleared so the next call retries
    assert client._model is None


# ── 20. _check_model_available — granite in project → different hint ──────────

def test_check_model_available_names_granite_alternatives_when_present():
    """
    When Granite models ARE available but the specific one requested is not,
    the error message should name the available Granite alternatives.
    """
    from app.core.granite_client import GraniteClient, GraniteError

    client = GraniteClient.__new__(GraniteClient)
    client._model_id = "ibm/granite-4-h-small"
    client._time_limit_ms = 60_000
    client._settings = MagicMock(
        watsonx_api_key="fake-key-xxxxxxxx",
        watsonx_project_id="fake-proj-xxxxxxxx",
    )

    mock_model = MagicMock()
    mock_model._client.foundation_models.get_model_specs.return_value = {
        "resources": [
            {"model_id": "ibm/granite-13b-chat-v2"},
            {"model_id": "ibm/granite-7b-lab"},
        ]
    }
    client._model = mock_model

    with pytest.raises(GraniteError) as exc_info:
        client._check_model_available()

    msg = str(exc_info.value)
    # Should list the available Granite models as alternatives
    assert "ibm/granite-13b-chat-v2" in msg or "ibm/granite-7b-lab" in msg


# ── 21. _check_model_available — get_model_specs auth failure ─────────────────

def test_check_model_available_raises_auth_error_on_401():
    """
    If get_model_specs() returns a 401, _check_model_available must raise
    GraniteAuthError, not a generic GraniteError.
    """
    from app.core.granite_client import GraniteClient, GraniteAuthError

    client = GraniteClient.__new__(GraniteClient)
    client._model_id = "ibm/granite-4-h-small"
    client._time_limit_ms = 60_000
    client._settings = MagicMock(
        watsonx_api_key="fake-key-xxxxxxxx",
        watsonx_project_id="fake-proj-xxxxxxxx",
    )

    mock_model = MagicMock()
    mock_model._client.foundation_models.get_model_specs.side_effect = Exception(
        "401 Unauthorized: invalid token"
    )
    client._model = mock_model

    with pytest.raises(GraniteAuthError, match="authentication failed"):
        client._check_model_available()


# ── 22. ModelInference now uses validate=False ────────────────────────────────

def test_get_model_passes_validate_false_to_model_inference():
    """
    _get_model() must pass validate=False to ModelInference so the SDK does
    not make its own get_model_specs() network call during construction.
    Our _check_model_available() handles this explicitly instead.
    """
    from app.core.granite_client import GraniteClient

    client = GraniteClient.__new__(GraniteClient)
    client._model_id = "ibm/granite-4-h-small"
    client._time_limit_ms = 60_000
    client._settings = MagicMock(
        watsonx_configured=True,
        watsonx_url="https://eu-gb.ml.cloud.ibm.com",
        watsonx_api_key="fake-key-xxxxxxxx",
        watsonx_project_id="fake-proj-xxxxxxxx",
        granite_time_limit_ms=60_000,
    )
    client._model = None

    captured_kwargs: dict = {}

    def _mock_model_inference(**kwargs):
        captured_kwargs.update(kwargs)
        mock = MagicMock()
        mock._client.foundation_models.get_model_specs.return_value = {
            "resources": [{"model_id": "ibm/granite-4-h-small"}]
        }
        return mock

    with patch("ibm_watsonx_ai.foundation_models.ModelInference", side_effect=_mock_model_inference):
        with patch("ibm_watsonx_ai.Credentials", return_value=MagicMock()):
            client._get_model()

    assert captured_kwargs.get("validate") is False, (
        "ModelInference must be called with validate=False; "
        "got validate=%r" % captured_kwargs.get("validate")
    )


# ── 23. /ai/test endpoint — model not in project (503 with clear detail) ──────

@pytest.mark.asyncio
async def test_ai_test_endpoint_returns_503_when_model_unavailable(client):
    """
    When GraniteClient raises GraniteError (model not in project),
    GET /ai/test must return HTTP 503 with a detail dict containing
    'error_type' and an actionable 'message' — not just 'WMLClientError'.
    """
    from app.core.granite_client import GraniteError

    clear_message = (
        "Model 'ibm/granite-4-h-small' is not available in this project. "
        "Available models: ['meta-llama/llama-3-3-70b-instruct']. "
        "No IBM Granite models are available in this project."
    )

    mock_client = MagicMock()
    mock_client.generate_async = AsyncMock(side_effect=GraniteError(clear_message))

    mock_settings = MagicMock()
    mock_settings.ai_mock_mode = False
    mock_settings.watsonx_configured = True
    mock_settings.granite_model_id = "ibm/granite-4-h-small"
    mock_settings.watsonx_url = "https://eu-gb.ml.cloud.ibm.com"

    # Patch get_settings in the api module's own namespace so the already-imported
    # reference in ai.py is replaced.
    with patch("app.api.v1.ai.get_settings", return_value=mock_settings):
        with patch("app.core.granite_client.get_granite_client", return_value=mock_client):
            response = await client.get("/api/v1/ai/test")

    assert response.status_code == 503, response.text
    detail = response.json()["detail"]
    assert detail["connected"] is False
    assert detail["error_type"] == "GraniteError"
    # The message must be the actual error text — not just 'WMLClientError'
    assert "WMLClientError" not in detail["message"] or clear_message in detail["message"]
