"""
Answer evaluation service.

Routing logic:
  AI_MOCK_MODE=true  → mock_ai.get_mock_evaluation()        [labelled as mock]
  AI_MOCK_MODE=false → Granite via GraniteClient.generate() [real IBM output]
"""
from __future__ import annotations
import logging
from typing import Any

from app.config import get_settings
from app.ai.granite_prompts import build_evaluation_prompt
from app.ai.mock_ai import get_mock_evaluation
from app.utils.json_repair import parse_json_safe

logger = logging.getLogger(__name__)

VALID_VERDICTS = {"excellent", "good", "needs_improvement", "incomplete"}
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
    Evaluate a candidate's answer.

    Returns:
        {
            "scores": {technical_correctness, relevance, ...},
            "overall_score": float,
            "strengths": [...],
            "weaknesses": [...],
            "missing_concepts": [...],
            "improved_answer": str,
            "verdict": str,
            "mock_mode": bool,
            "model_id": str | None,
        }

    Note: scores reflect answer quality only and do not predict hiring outcomes.
    """
    if not candidate_answer.strip():
        return {
            "scores": {k: 0.0 for k in RUBRIC_KEYS},
            "overall_score": 0.0,
            "strengths": [],
            "weaknesses": ["No answer was provided."],
            "missing_concepts": [],
            "improved_answer": "",
            "verdict": "incomplete",
            "mock_mode": get_settings().ai_mock_mode,
            "model_id": None,
        }

    if get_settings().ai_mock_mode:
        logger.info("AI_MOCK_MODE=true — returning mock evaluation")
        result = get_mock_evaluation()
        result.pop("_mock", None)
        result["mock_mode"] = True
        result["model_id"] = None
        return result

    # ── Live IBM Granite path ────────────────────────────────────────────────
    from app.core.granite_client import get_granite_client, GraniteError

    prompt = build_evaluation_prompt(
        question=question,
        candidate_answer=candidate_answer,
        question_type=question_type,
        experience_level=experience_level,
        target_role=target_role,
    )

    client = get_granite_client()
    raw = await client.generate_async(prompt)

    try:
        parsed = parse_json_safe(raw)
    except (ValueError, Exception) as exc:
        logger.error("Failed to parse Granite evaluation response: %s | raw[:300]=%s", exc, raw[:300])
        raise GraniteError(
            "Granite returned a response that could not be parsed. Please try again."
        ) from exc

    # Unwrap: Granite sometimes wraps the evaluation object in a list
    if isinstance(parsed, list):
        if parsed and isinstance(parsed[0], dict):
            logger.info("Granite evaluation wrapped in list — extracting first element")
            parsed = parsed[0]
        else:
            raise GraniteError("Granite returned an unexpected format (expected a JSON object).")

    if not isinstance(parsed, dict):
        raise GraniteError(
            f"Granite returned an unexpected format (expected a JSON object, got {type(parsed).__name__})."
        )

    # Normalise scores
    raw_scores = parsed.get("scores", {}) or {}
    scores = {k: _clamp(raw_scores.get(k, 5.0)) for k in RUBRIC_KEYS}
    overall = round(sum(scores.values()) / len(scores), 1)

    verdict = str(parsed.get("verdict", "good")).lower()
    if verdict not in VALID_VERDICTS:
        # Infer from score
        if overall >= 8:
            verdict = "excellent"
        elif overall >= 6:
            verdict = "good"
        elif overall >= 3:
            verdict = "needs_improvement"
        else:
            verdict = "incomplete"

    return {
        "scores": scores,
        "overall_score": float(parsed.get("overall_score", overall)),
        "strengths": parsed.get("strengths", []) if isinstance(parsed.get("strengths"), list) else [],
        "weaknesses": parsed.get("weaknesses", []) if isinstance(parsed.get("weaknesses"), list) else [],
        "missing_concepts": parsed.get("missing_concepts", []) if isinstance(parsed.get("missing_concepts"), list) else [],
        "improved_answer": str(parsed.get("improved_answer", "")).strip(),
        "verdict": verdict,
        "mock_mode": False,
        "model_id": get_settings().granite_model_id,
    }
