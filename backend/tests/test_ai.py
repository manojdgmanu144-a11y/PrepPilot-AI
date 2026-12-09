"""
Tests for AI endpoints (generate-questions, evaluate-answer, ai/status).

These tests run with AI_MOCK_MODE=true (the default in .env) so no IBM
credentials are required. They verify:
  - Correct HTTP status codes
  - Response schema correctness
  - Mock-mode flag presence
  - Input validation (bad payloads → 422)
  - Empty-answer edge case
"""
import pytest
from httpx import AsyncClient


# ── AI Status ─────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_ai_status(client: AsyncClient):
    response = await client.get("/api/v1/ai/status")
    assert response.status_code == 200, response.text
    data = response.json()
    assert "ai_mock_mode" in data
    assert "watsonx_configured" in data
    assert data["ready"] is True
    # In mock mode, mock_warning must be present
    assert data["ai_mock_mode"] is True
    assert data["mock_warning"] is not None
    assert "MOCK MODE" in data["mock_warning"]


# ── Question Generation ───────────────────────────────────────────────────────

VALID_GEN_PAYLOAD = {
    "target_role": "python_developer",
    "experience_level": "intermediate",
    "question_type": "technical",
    "skills": ["Python", "FastAPI", "Docker"],
    "num_questions": 3,
}


@pytest.mark.asyncio
async def test_generate_questions_mock(client: AsyncClient):
    response = await client.post("/api/v1/ai/generate-questions", json=VALID_GEN_PAYLOAD)
    assert response.status_code == 200, response.text
    data = response.json()

    # Mock mode flag must be true and warning must be present
    assert data["mock_mode"] is True
    assert data["mock_warning"] is not None
    assert "MOCK MODE" in data["mock_warning"]
    assert data["model_id"] is None

    # Questions list
    assert isinstance(data["questions"], list)
    assert len(data["questions"]) > 0

    # Each question must have the required fields
    for q in data["questions"]:
        assert "question" in q and len(q["question"]) > 5
        assert "category" in q
        assert "difficulty" in q
        assert "sample_answer" in q
        assert "key_points" in q
        assert isinstance(q["key_points"], list)


@pytest.mark.asyncio
async def test_generate_questions_all_roles(client: AsyncClient):
    roles = ["software_developer", "java_developer", "data_analyst", "ai_ml_engineer"]
    for role in roles:
        payload = {**VALID_GEN_PAYLOAD, "target_role": role}
        response = await client.post("/api/v1/ai/generate-questions", json=payload)
        assert response.status_code == 200, f"Failed for role {role}: {response.text}"
        assert len(response.json()["questions"]) > 0


@pytest.mark.asyncio
async def test_generate_questions_all_types(client: AsyncClient):
    for qtype in ["technical", "behavioural", "hr", "project"]:
        payload = {**VALID_GEN_PAYLOAD, "question_type": qtype}
        response = await client.post("/api/v1/ai/generate-questions", json=payload)
        assert response.status_code == 200, f"Failed for type {qtype}: {response.text}"


@pytest.mark.asyncio
async def test_generate_questions_invalid_type(client: AsyncClient):
    bad = {**VALID_GEN_PAYLOAD, "question_type": "invalid_type"}
    response = await client.post("/api/v1/ai/generate-questions", json=bad)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_generate_questions_clamps_num(client: AsyncClient):
    # num_questions=0 is below minimum (ge=1) → 422
    bad = {**VALID_GEN_PAYLOAD, "num_questions": 0}
    response = await client.post("/api/v1/ai/generate-questions", json=bad)
    assert response.status_code == 422

    # num_questions=10 is the max → should work
    ok = {**VALID_GEN_PAYLOAD, "num_questions": 10}
    response = await client.post("/api/v1/ai/generate-questions", json=ok)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_generate_questions_with_topic_hint(client: AsyncClient):
    payload = {**VALID_GEN_PAYLOAD, "topic_hint": "Data Structures and Algorithms"}
    response = await client.post("/api/v1/ai/generate-questions", json=payload)
    assert response.status_code == 200


# ── Answer Evaluation ─────────────────────────────────────────────────────────

VALID_EVAL_PAYLOAD = {
    "question": "What is the difference between a list and a tuple in Python?",
    "candidate_answer": "A list is mutable while a tuple is immutable. Lists use square brackets and tuples use parentheses.",
    "question_type": "technical",
    "experience_level": "beginner",
    "target_role": "python_developer",
}


@pytest.mark.asyncio
async def test_evaluate_answer_mock(client: AsyncClient):
    response = await client.post("/api/v1/ai/evaluate-answer", json=VALID_EVAL_PAYLOAD)
    assert response.status_code == 200, response.text
    data = response.json()

    # Mock mode
    assert data["mock_mode"] is True
    assert data["mock_warning"] is not None

    # Scores shape
    scores = data["scores"]
    for key in ["technical_correctness", "relevance", "conceptual_understanding", "completeness", "communication_clarity"]:
        assert key in scores
        assert 0 <= scores[key] <= 10

    # Required fields
    assert 0 <= data["overall_score"] <= 10
    assert isinstance(data["strengths"], list)
    assert isinstance(data["weaknesses"], list)
    assert isinstance(data["missing_concepts"], list)
    assert isinstance(data["improved_answer"], str)
    assert data["verdict"] in {"excellent", "good", "needs_improvement", "incomplete"}
    assert "score_disclaimer" in data


@pytest.mark.asyncio
async def test_evaluate_empty_answer(client: AsyncClient):
    payload = {**VALID_EVAL_PAYLOAD, "candidate_answer": ""}
    response = await client.post("/api/v1/ai/evaluate-answer", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["verdict"] == "incomplete"
    assert data["overall_score"] == 0.0


@pytest.mark.asyncio
async def test_evaluate_missing_question(client: AsyncClient):
    bad = {**VALID_EVAL_PAYLOAD, "question": "hi"}  # too short — min_length=5
    response = await client.post("/api/v1/ai/evaluate-answer", json=bad)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_evaluate_invalid_experience(client: AsyncClient):
    bad = {**VALID_EVAL_PAYLOAD, "experience_level": "expert"}
    response = await client.post("/api/v1/ai/evaluate-answer", json=bad)
    assert response.status_code == 422


# ── JSON repair utility ───────────────────────────────────────────────────────

def test_json_repair_plain():
    from app.utils.json_repair import parse_json_safe
    result = parse_json_safe('[{"question": "test", "category": "technical"}]')
    assert isinstance(result, list)
    assert result[0]["question"] == "test"


def test_json_repair_fence():
    from app.utils.json_repair import parse_json_safe
    fenced = '```json\n[{"question": "test"}]\n```'
    result = parse_json_safe(fenced)
    assert isinstance(result, list)


def test_json_repair_prose_prefix():
    from app.utils.json_repair import parse_json_safe
    with_prose = 'Here are the questions:\n[{"question": "test"}]'
    result = parse_json_safe(with_prose)
    assert isinstance(result, list)


# ── Live Granite test endpoint ────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_ai_test_endpoint_in_mock_mode(client: AsyncClient):
    """
    GET /ai/test in mock mode must return connected=False and explain that
    Granite was not contacted, without attempting any real IBM API call.
    """
    response = await client.get("/api/v1/ai/test")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["connected"] is False
    assert data["mock_mode"] is True
    assert "AI_MOCK_MODE=true" in data["message"]
    assert data["model_id"] is None
    assert data["latency_ms"] is None


# ── Additional JSON repair tests (Phase 2 — prompt-primed array recovery) ────

def test_json_repair_prompt_primed_single_object():
    """
    When the prompt ends with '[' Granite outputs '{...}' (no leading '[').
    parse_json_safe correctly returns the dict; _extract_question_items wraps it.
    This tests the full pipeline: parse → extract → list of questions.
    """
    from app.utils.json_repair import parse_json_safe
    from app.services.question_service import _extract_question_items
    granite_continues_from_prompt = (
        '{"question": "What is a decorator in Python?", '
        '"category": "technical", "difficulty": "beginner", '
        '"key_points": ["Wraps a function", "Uses @syntax"], '
        '"sample_answer": "A decorator modifies the behaviour of a function.", '
        '"tips": "Practice writing a simple timing decorator."}'
    )
    # parse_json_safe returns the dict (it IS valid JSON)
    parsed = parse_json_safe(granite_continues_from_prompt)
    # _extract_question_items wraps a single question dict into a list
    items = _extract_question_items(parsed)
    assert isinstance(items, list), f"Expected list, got {type(items)}"
    assert len(items) == 1
    assert items[0]["question"] == "What is a decorator in Python?"


def test_json_repair_prompt_primed_multi_object():
    """
    Granite outputs multiple objects with comma between them and a closing ']'.
    _try_recover_primed_array prepends '[' to produce a valid array.
    """
    from app.utils.json_repair import parse_json_safe
    # This format has ']' at the end (Granite adds it when primed with '[')
    two_questions_with_bracket = (
        '{"question": "Q1?", "category": "technical", "difficulty": "beginner", '
        '"key_points": ["A", "B"], "sample_answer": "SA1", "tips": "T1"},\n'
        '{"question": "Q2?", "category": "technical", "difficulty": "intermediate", '
        '"key_points": ["C"], "sample_answer": "SA2", "tips": "T2"}\n]'
    )
    # _try_recover_primed_array prepends '[' → produces valid JSON array
    result = parse_json_safe(two_questions_with_bracket)
    assert isinstance(result, list)
    assert len(result) == 2
    assert result[0]["question"] == "Q1?"
    assert result[1]["question"] == "Q2?"


def test_json_repair_dict_wrapped_questions():
    """
    Granite wraps the array under 'interview_questions' key.
    _extract_question_items must unwrap it.
    """
    from app.utils.json_repair import parse_json_safe
    from app.services.question_service import _extract_question_items
    wrapped = (
        '{"interview_questions": ['
        '{"question": "Explain OOP", "category": "technical", "difficulty": "beginner", '
        '"key_points": ["Encapsulation"], "sample_answer": "OOP organises code.", "tips": "Study SOLID."}'
        ']}'
    )
    parsed = parse_json_safe(wrapped)
    items = _extract_question_items(parsed)
    assert len(items) == 1
    assert items[0]["question"] == "Explain OOP"


def test_json_repair_dict_wrapped_question_list_key():
    """'question_list' wrapper key must be supported."""
    from app.utils.json_repair import parse_json_safe
    from app.services.question_service import _extract_question_items
    wrapped = '{"question_list": [{"question": "What is REST?"}]}'
    parsed = parse_json_safe(wrapped)
    items = _extract_question_items(parsed)
    assert len(items) == 1
    assert items[0]["question"] == "What is REST?"


def test_json_repair_single_question_dict():
    """A single question dict (not wrapped in array) must return [question]."""
    from app.services.question_service import _extract_question_items
    q = {"question": "What is MVC?", "category": "technical"}
    items = _extract_question_items(q)
    assert items == [q]


def test_json_repair_fence_with_primed_content():
    """Fenced content that starts with '{' (prompt-primed) must be recovered."""
    from app.utils.json_repair import parse_json_safe
    fenced = '```json\n{"question": "What is async/await?", "category": "technical", "difficulty": "intermediate", "key_points": ["non-blocking"], "sample_answer": "Async/await lets you write asynchronous code.", "tips": "Practice with asyncio."}\n```'
    result = parse_json_safe(fenced)
    # Should produce either the dict directly or a list containing it
    assert result is not None


def test_normalise_role_slug():
    """_normalise_role_slug must convert display names to slugs."""
    from app.services.question_service import _normalise_role_slug
    assert _normalise_role_slug("Python Developer") == "python_developer"
    assert _normalise_role_slug("data-analyst") == "data_analyst"
    assert _normalise_role_slug("java_developer") == "java_developer"
    assert _normalise_role_slug("  Software Engineer  ") == "software_engineer"
    assert _normalise_role_slug("AI ML Engineer") == "ai_ml_engineer"


def test_resolve_role_source():
    """_resolve_role_source must map known slugs and aliases correctly."""
    from app.services.rag_service import _resolve_role_source
    assert _resolve_role_source("python_developer") == "python_developer"
    assert _resolve_role_source("java_developer") == "software_developer"
    assert _resolve_role_source("software_engineer") == "software_developer"
    assert _resolve_role_source("data_scientist") == "data_analyst"
    assert _resolve_role_source("ml_engineer") == "ai_ml_engineer"
    # Seniority prefix stripping
    assert _resolve_role_source("senior_python_developer") == "python_developer"
    assert _resolve_role_source("junior_data_analyst") == "data_analyst"
    # Unknown role → None
    assert _resolve_role_source("unknown_role_xyz") is None


def test_question_gen_params_has_1800_tokens():
    """QUESTION_GEN_PARAMS must have higher token limit than DEFAULT_PARAMS."""
    from app.core.granite_client import QUESTION_GEN_PARAMS, DEFAULT_PARAMS
    assert QUESTION_GEN_PARAMS["max_new_tokens"] >= 1800
    assert QUESTION_GEN_PARAMS["max_new_tokens"] > DEFAULT_PARAMS["max_new_tokens"]
    assert "time_limit" in QUESTION_GEN_PARAMS
