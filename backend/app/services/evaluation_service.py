
"""
Answer evaluation service.

Routing logic:
  AI_MOCK_MODE=true  -> mock_ai.get_mock_evaluation()
  AI_MOCK_MODE=false -> Granite via GraniteClient.generate_async()
"""
from __future__ import annotations

import logging
from typing import Any

from app.config import get_settings
from app.ai.granite_prompts import build_evaluation_prompt
from app.ai.mock_ai import get_mock_evaluation
from app.utils.json_repair import parse_json_safe

logger = logging.getLogger(__name__)

VALID_VERDICTS = {
    "excellent",
    "good",
    "needs_improvement",
    "incomplete",
}

RUBRIC_KEYS = {
    "technical_correctness",
    "relevance",
    "conceptual_understanding",
    "completeness",
    "communication_clarity",
}


def _clamp(value: Any, lo: float = 0.0, hi: float = 10.0) -> float:
    try:
        return max(lo, min(hi, float(value)))
    except (TypeError, ValueError):
        return 5.0


async def evaluate_answer(
    *,
    question: str,
    candidate_answer: str,
    question_type: str,
    experience_level: str,
    target_role: str,
) -> dict[str, Any]:
    """
    Evaluate a candidate's interview answer.

    Returns scores, feedback, an improved answer, verdict,
    mock mode status, and the Granite model ID.
    """

    # Handle empty answers without calling Granite.
    if not candidate_answer.strip():
        return {
            "scores": {key: 0.0 for key in RUBRIC_KEYS},
            "overall_score": 0.0,
            "strengths": [],
            "weaknesses": ["No answer was provided."],
            "missing_concepts": [],
            "improved_answer": "",
            "verdict": "incomplete",
            "mock_mode": get_settings().ai_mock_mode,
            "model_id": None,
        }

    # Preserve existing mock-mode behaviour.
    if get_settings().ai_mock_mode:
        logger.info("AI_MOCK_MODE=true - returning mock evaluation")

        result = get_mock_evaluation()
        result.pop("_mock", None)
        result["mock_mode"] = True
        result["model_id"] = None

        return result

    # Live IBM Granite evaluation.
    from app.core.granite_client import (
        get_granite_client,
        GraniteError,
    )

    prompt = build_evaluation_prompt(
        question=question,
        candidate_answer=candidate_answer,
        question_type=question_type,
        experience_level=experience_level,
        target_role=target_role,
    )

    client = get_granite_client()
    raw = await client.generate_async(prompt)

    # Parse Granite JSON response.
    try:
        parsed = parse_json_safe(raw)
    except Exception as exc:
        logger.error(
            "Failed to parse Granite evaluation response: %s | raw[:300]=%s",
            exc,
            raw[:300],
        )
        raise GraniteError(
            "Granite returned a response that could not be parsed. Please try again."
        ) from exc

    # Granite sometimes wraps the evaluation object in a list.
    if isinstance(parsed, list):
        if parsed and isinstance(parsed[0], dict):
            logger.info(
                "Granite evaluation wrapped in list - extracting first element"
            )
            parsed = parsed[0]
        else:
            raise GraniteError(
                "Granite returned an unexpected format (expected a JSON object)."
            )

    if not isinstance(parsed, dict):
        raise GraniteError(
            "Granite returned an unexpected evaluation format."
        )

    # Validate the scores object.
    raw_scores = parsed.get("scores")

    if not isinstance(raw_scores, dict):
        logger.error("Granite evaluation is missing the scores object.")
        raise GraniteError(
            "Granite evaluation is missing a valid scores object. Please retry."
        )

    missing_keys = RUBRIC_KEYS - raw_scores.keys()

    if missing_keys:
        logger.error(
            "Granite evaluation missing score fields: %s. Returned fields: %s",
            sorted(missing_keys),
            sorted(raw_scores.keys()),
        )
        raise GraniteError(
            "Granite evaluation is incomplete. Missing scores: "
            + ", ".join(sorted(missing_keys))
        )

    # Validate every score.
    scores: dict[str, float] = {}

    for key in RUBRIC_KEYS:
        value = raw_scores[key]

        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise GraniteError(
                f"Granite returned an invalid numeric score for {key}."
            )

        numeric_value = float(value)

        if not 0.0 <= numeric_value <= 10.0:
            raise GraniteError(
                f"Granite returned an out-of-range score for {key}."
            )

        scores[key] = numeric_value

    # Calculate overall score from the five validated dimensions.
    overall = round(sum(scores.values()) / len(scores), 1)

    logger.info(
        "Granite evaluation validated successfully. Scores: %s | Overall: %.1f",
        scores,
        overall,
    )

    # Validate or infer verdict.
    verdict = str(parsed.get("verdict", "good")).lower()

    if verdict not in VALID_VERDICTS:
        if overall >= 8:
            verdict = "excellent"
        elif overall >= 6:
            verdict = "good"
        elif overall >= 3:
            verdict = "needs_improvement"
        else:
            verdict = "incomplete"

    # Return the validated evaluation.
    return {
        "scores": scores,
        "overall_score": overall,
        "strengths": (
            parsed.get("strengths", [])
            if isinstance(parsed.get("strengths"), list)
            else []
        ),
        "weaknesses": (
            parsed.get("weaknesses", [])
            if isinstance(parsed.get("weaknesses"), list)
            else []
        ),
        "missing_concepts": (
            parsed.get("missing_concepts", [])
            if isinstance(parsed.get("missing_concepts"), list)
            else []
        ),
        "improved_answer": str(
            parsed.get("improved_answer", "")
        ).strip(),
        "verdict": verdict,
        "mock_mode": False,
        "model_id": get_settings().granite_model_id,
    }
