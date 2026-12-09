
"""
Interview question generation service.

Supports IBM Granite JSON arrays and dictionary-wrapped responses.
Preserves RAG retrieval, source citations, validation and mock mode.
"""
from __future__ import annotations

import logging
import re
from typing import Any

from app.config import get_settings
from app.ai.granite_prompts import (
    build_question_generation_prompt,
    build_rag_question_generation_prompt,
)
from app.ai.mock_ai import get_mock_questions
from app.utils.json_repair import parse_json_safe

logger = logging.getLogger(__name__)

VALID_QUESTION_TYPES = {"technical", "behavioural", "hr", "project"}
VALID_DIFFICULTIES = {"beginner", "intermediate", "advanced"}

# All known wrapper keys Granite might use around the question array
_WRAPPER_KEYS = (
    "questions",
    "interview_questions",
    "generated_questions",
    "question_list",
    "items",
    "results",
    "data",
    "output",
    "content",
)

# All known question-text field names Granite might use
_QUESTION_TEXT_KEYS = (
    "question", "Question", "text", "prompt", "question_text",
    "title", "q", "interview_question", "content", "body",
)


def _normalise_role_slug(role: str) -> str:
    """
    Convert a free-text role name into the slug used by ROLE_TO_KB_FILTER.

    Examples:
        "Python Developer"  → "python_developer"
        "python developer"  → "python_developer"
        "data-analyst"      → "data_analyst"
        "java_developer"    → "java_developer"   (already a slug)
    """
    return re.sub(r"[\s\-]+", "_", role.strip()).lower()


def _as_string_list(value: Any) -> list[str]:
    """Normalize a list of strings from Granite."""
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []


def _extract_question_items(parsed: Any) -> list[Any]:
    """
    Accept all common Granite response structures.

    Supported shapes:
      1. Direct JSON array:                 [{...}, {...}]
      2. Dict with known wrapper key:       {"questions": [{...}]}
      3. Any dict whose value is a list     {"interview_questions": [{...}]}
         of question dicts (heuristic check)
      4. Single question dict:              {"question": "...", ...}
    """
    if isinstance(parsed, list):
        return parsed

    if isinstance(parsed, dict):
        # Priority 1: single question object — the dict itself IS the question.
        # Must be checked BEFORE the list-fallback so that a question dict with
        # a 'key_points' list is not mistaken for a wrapper containing questions.
        if any(key in parsed for key in _QUESTION_TEXT_KEYS):
            return [parsed]

        # Priority 2: known wrapper keys
        for key in _WRAPPER_KEYS:
            value = parsed.get(key)
            if isinstance(value, list) and value:
                return value

        # Priority 3: heuristic — first list value whose elements are dicts
        # with a question-text key (catches novel wrapper key names)
        for value in parsed.values():
            if isinstance(value, list) and value:
                first = value[0]
                if isinstance(first, dict) and any(k in first for k in _QUESTION_TEXT_KEYS):
                    return value

    return []


def _normalize_question(
    item: Any,
    question_type: str,
    experience_level: str,
) -> dict[str, Any] | None:
    """Convert a Granite question into the application's standard format."""
    if isinstance(item, str):
        question_text = item.strip()
        data = {}
    elif isinstance(item, dict):
        data = item
        # Try every known question-text key alias
        question_text = ""
        for _k in _QUESTION_TEXT_KEYS:
            _v = data.get(_k)
            if _v and str(_v).strip():
                question_text = str(_v).strip()
                break
        # Last resort: if only one string value exists in the dict, use it
        if not question_text:
            str_values = [str(v).strip() for v in data.values()
                          if isinstance(v, str) and len(str(v).strip()) > 10]
            if len(str_values) == 1:
                question_text = str_values[0]
    else:
        return None

    if not question_text:
        logger.debug("_normalize_question: could not find question text in item keys=%s",
                     list(item.keys()) if isinstance(item, dict) else type(item).__name__)
        return None

    category = str(data.get("category") or question_type).strip().lower()
    difficulty = str(
        data.get("difficulty") or experience_level
    ).strip().lower()

    if category not in VALID_QUESTION_TYPES:
        category = (
            question_type
            if question_type in VALID_QUESTION_TYPES
            else "technical"
        )

    if difficulty not in VALID_DIFFICULTIES:
        difficulty = (
            experience_level
            if experience_level in VALID_DIFFICULTIES
            else "beginner"
        )

    sample_answer = (
        data.get("sample_answer")
        or data.get("sampleAnswer")
        or data.get("answer")
        or ""
    )

    tips = (
        data.get("tips")
        or data.get("improvement_tips")
        or data.get("improvementTips")
        or ""
    )

    return {
        "question": question_text,
        "category": category,
        "difficulty": difficulty,
        "key_points": _as_string_list(
            data.get("key_points")
            or data.get("expected_points")
            or data.get("keyPoints")
            or []
        ),
        "sample_answer": str(sample_answer).strip(),
        "tips": (
            str(tips).strip()
            if isinstance(tips, str)
            else "; ".join(_as_string_list(tips))
        ),
    }


async def generate_questions(
    *,
    target_role: str,
    experience_level: str,
    question_type: str,
    skills: list[str],
    num_questions: int = 5,
    topic_hint: str | None = None,
    use_rag: bool = True,
) -> dict[str, Any]:
    """Generate interview questions using mock mode or IBM Granite."""

    num_questions = max(1, min(num_questions, 10))

    if get_settings().ai_mock_mode:
        logger.info(
            "AI_MOCK_MODE=true — returning mock questions for role: %s",
            target_role,
        )
        questions = get_mock_questions(
            role=target_role,
            num=num_questions,
        )
        clean = [
            {key: value for key, value in question.items() if key != "_mock"}
            for question in questions
        ]

        return {
            "questions": clean,
            "mock_mode": True,
            "model_id": None,
            "retrieval_grounded": False,
            "sources": [],
        }

    from app.core.granite_client import get_granite_client, GraniteError, QUESTION_GEN_PARAMS

    # Normalise role to slug form for RAG filtering (e.g. "Python Developer" → "python_developer")
    role_slug = _normalise_role_slug(target_role)

    retrieval_result = {
        "context_text": "",
        "sources": [],
        "retrieval_grounded": False,
    }

    if use_rag:
        try:
            from app.services.rag_service import retrieve_context

            # Build a semantically rich retrieval query
            role_display = target_role.replace("_", " ")
            skills_phrase = ", ".join(skills[:4]) if skills else ""
            retrieval_query = (
                f"{question_type} interview questions for {role_display}"
            )
            if topic_hint:
                retrieval_query += f": {topic_hint}"
            elif skills_phrase:
                retrieval_query += f" covering {skills_phrase}"

            retrieval_result = await retrieve_context(
                query=retrieval_query,
                job_role=role_slug,
                question_type=question_type,
                n_results=6,
                topic_hint=topic_hint,
            )

            if retrieval_result.get("retrieval_grounded"):
                logger.info(
                    "RAG: retrieved %d chunks for '%s' question generation",
                    retrieval_result.get("chunks_used", 0),
                    target_role,
                )
            else:
                logger.info(
                    "RAG: no relevant chunks found — using standard prompt"
                )

        except Exception as exc:
            logger.warning(
                "RAG retrieval failed: %s — falling back to standard prompt",
                exc,
            )

    if (
        retrieval_result.get("retrieval_grounded")
        and retrieval_result.get("context_text")
    ):
        prompt = build_rag_question_generation_prompt(
            target_role=target_role,
            experience_level=experience_level,
            question_type=question_type,
            skills=skills,
            num_questions=num_questions,
            topic_hint=topic_hint,
            retrieved_context=retrieval_result["context_text"],
        )
    else:
        prompt = build_question_generation_prompt(
            target_role=target_role,
            experience_level=experience_level,
            question_type=question_type,
            skills=skills,
            num_questions=num_questions,
            topic_hint=topic_hint,
        )

    client = get_granite_client()
    # Use dedicated question-generation params with higher token limit
    raw = await client.generate_async(prompt, params=QUESTION_GEN_PARAMS)

    try:
        parsed = parse_json_safe(raw)
    except Exception as exc:
        logger.error(
            "Failed to parse Granite response: %s | response_length=%d | "
            "first_200_chars=%r",
            exc,
            len(raw),
            raw[:200],
        )
        raise GraniteError(
            "Granite returned a response that could not be parsed as valid JSON. "
            f"Response starts with: {raw[:120]!r}"
        ) from exc

    logger.info(
        "Granite response parsed: type=%s, response_length=%d",
        type(parsed).__name__,
        len(raw),
    )

    items = _extract_question_items(parsed)

    if not items:
        logger.error(
            "Granite returned unsupported JSON structure. "
            "Parsed type: %s, top-level keys: %s, raw[:300]=%r",
            type(parsed).__name__,
            list(parsed.keys()) if isinstance(parsed, dict) else
            (f"list[{type(parsed[0]).__name__}]" if isinstance(parsed, list) and parsed else "empty"),
            raw[:300],
        )
        raise GraniteError(
            "Granite returned JSON, but no question items could be extracted. "
            f"Response structure: {type(parsed).__name__}"
        )

    questions = []

    for item in items:
        question = _normalize_question(
            item,
            question_type,
            experience_level,
        )

        if question:
            questions.append(question)
        else:
            logger.debug(
                "Skipped item that could not be normalized: type=%s keys=%s",
                type(item).__name__,
                list(item.keys()) if isinstance(item, dict) else repr(item)[:60],
            )

        if len(questions) >= num_questions:
            break

    if not questions:
        logger.error(
            "No questions normalized from %d items. First item: %r",
            len(items), items[0] if items else None,
        )
        raise GraniteError(
            "Granite returned JSON, but no usable question text was found. "
            f"Items had keys: {[list(i.keys()) if isinstance(i, dict) else type(i).__name__ for i in items[:3]]}"
        )

    logger.info(
        "Successfully normalized %d interview questions from Granite",
        len(questions),
    )

    return {
        "questions": questions,
        "mock_mode": False,
        "model_id": get_settings().granite_model_id,
        "retrieval_grounded": retrieval_result.get(
            "retrieval_grounded", False
        ),
        "sources": retrieval_result.get("sources", []),
    }
