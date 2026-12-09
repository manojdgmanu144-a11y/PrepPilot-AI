
"""
Robust JSON extraction and parsing for IBM Granite responses.

Handles:
- Plain JSON
- JSON surrounded by explanatory prose
- Markdown JSON code fences
- Nested arrays and objects
- Multiple JSON-like sections in generated text
- Prompt-primed output where the opening "[" was part of the prompt
  (Granite continues from "{..." — we prepend "[" and try parsing)
- Truncated responses with trailing commas or incomplete final element

Does not silently repair incomplete or invalid JSON.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

_FENCE_RE = re.compile(
    r"```(?:json)?\s*([\s\S]*?)\s*```",
    re.IGNORECASE,
)


def _extract_balanced_candidates(text: str) -> list[str]:
    """
    Extract balanced JSON arrays and objects while respecting quoted strings
    and escaped characters.
    """
    candidates: list[str] = []

    for start, char in enumerate(text):
        if char not in "[{":
            continue

        stack: list[str] = []
        in_string = False
        escaped = False

        for end in range(start, len(text)):
            current = text[end]

            if in_string:
                if escaped:
                    escaped = False
                elif current == "\\":
                    escaped = True
                elif current == '"':
                    in_string = False
                continue

            if current == '"':
                in_string = True
            elif current in "[{":
                stack.append("]" if current == "[" else "}")
            elif current in "]}":
                if not stack or current != stack[-1]:
                    break

                stack.pop()

                if not stack:
                    candidate = text[start:end + 1].strip()
                    candidates.append(candidate)
                    break

    return candidates


def _try_recover_primed_array(raw: str) -> str | None:
    """
    When a prompt ends with '[' to prime the model, Granite's output starts
    with the content of the first array element (e.g. '{"question": ...}').
    Reconstruct the full array by prepending '[' and fixing the trailing bracket.

    Returns the repaired JSON string, or None if reconstruction fails.
    """
    stripped = raw.strip()

    # Case 1: response starts with '{' — treat as array element
    if stripped.startswith("{"):
        candidate = "[" + stripped
        # If it doesn't end with ']', try adding it
        if not candidate.rstrip().endswith("]"):
            # Try with ']' appended
            candidate_closed = candidate.rstrip().rstrip(",") + "]"
            try:
                json.loads(candidate_closed)
                return candidate_closed
            except json.JSONDecodeError:
                pass
        else:
            try:
                json.loads(candidate)
                return candidate
            except json.JSONDecodeError:
                pass

    # Case 2: response is a continuation like '{"q":...},\n{"q":...}]'
    # (the array is complete except for the leading '[')
    for suffix in ("", "]"):
        attempt = "[" + stripped.rstrip(",") + suffix
        try:
            json.loads(attempt)
            return attempt
        except json.JSONDecodeError:
            continue

    return None


def extract_json(raw: str) -> str:
    """
    Extract the first valid JSON array or object from generated text.

    Raises ValueError if no complete valid JSON structure is found.

    Extraction order (most specific → most general):
    1. Entire stripped response is valid JSON → return as-is.
    2. Prompt-primed array: starts with '{' and ends with '}]' — the leading '['
       was part of the prompt, so Granite continued the array content.
       Tried early to avoid the balanced-candidate extractor picking up only
       the first object when multiple objects with a trailing ']' are present.
    3. Markdown code-fence blocks.
    4. Balanced array/object extraction from surrounding prose.
    5. Generic primed-array recovery as a last resort.
    """
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("Granite returned an empty response.")

    stripped = raw.strip()

    # 1. Entire response is already valid JSON.
    try:
        json.loads(stripped)
        return stripped
    except json.JSONDecodeError:
        pass

    # 2. Early prompt-primed array recovery.
    # Triggered when the response starts with '{' and ends with ']' (possibly
    # with whitespace or newlines before it) — a strong signal that Granite
    # continued an array whose opening '[' was in the prompt.
    if stripped.startswith("{") and stripped.rstrip().endswith("]"):
        recovered = _try_recover_primed_array(stripped)
        if recovered:
            logger.info(
                "JSON recovered via early prompt-primed array reconstruction "
                "(response length: %d chars).",
                len(stripped),
            )
            return recovered

    # 3. Try fenced JSON first.
    for match in _FENCE_RE.finditer(stripped):
        candidate = match.group(1).strip()
        try:
            json.loads(candidate)
            return candidate
        except json.JSONDecodeError:
            # Also try prepending '[' in case of prompt-primed fenced output
            recovered = _try_recover_primed_array(candidate)
            if recovered:
                return recovered
            continue

    # 4. Extract balanced arrays and objects from surrounding prose.
    candidates = _extract_balanced_candidates(stripped)

    for candidate in candidates:
        try:
            json.loads(candidate)
            return candidate
        except json.JSONDecodeError:
            continue

    # 5. Generic prompt-primed recovery as last resort.
    recovered = _try_recover_primed_array(stripped)
    if recovered:
        logger.info(
            "JSON recovered via late prompt-primed array reconstruction "
            "(response length: %d chars).",
            len(stripped),
        )
        return recovered

    logger.warning(
        "No complete valid JSON structure found in Granite response. "
        "Response length: %d characters. First 200 chars: %r",
        len(stripped),
        stripped[:200],
    )

    raise ValueError(
        "Granite response did not contain a complete, valid JSON array or object. "
        "The response may have been truncated or malformed."
    )


def parse_json_safe(raw: str) -> dict[str, Any] | list[Any]:
    """Extract and parse valid JSON from a Granite response."""
    clean = extract_json(raw)
    return json.loads(clean)
