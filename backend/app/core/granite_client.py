"""
IBM Granite / watsonx.ai client.

Design decisions:
- Synchronous `generate()` wrapped in asyncio.to_thread() for FastAPI async compatibility.
- ModelInference is instantiated once and cached (thread-safe read-only after init).
- All errors are converted to GraniteError with safe, non-secret messages.
- Never logs credentials, tokens, or personal data.
- When AI_MOCK_MODE=true this module is never called — mock_ai.py intercepts first.
- An explicit request timeout is enforced via GENERATION_TIMEOUT_SECONDS so a hung
  IBM endpoint cannot block a FastAPI worker indefinitely.
"""
from __future__ import annotations

import logging
import asyncio
from functools import lru_cache
from typing import Any

from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)

from app.config import get_settings

logger = logging.getLogger(__name__)

# ── Timeout (seconds) ─────────────────────────────────────────────────────────
# asyncio.wait_for wraps to_thread; raises asyncio.TimeoutError → GraniteTimeoutError
GENERATION_TIMEOUT_SECONDS = 90


# ── Custom exceptions ─────────────────────────────────────────────────────────

class GraniteError(Exception):
    """Raised for any IBM Granite / watsonx.ai failure."""

class GraniteAuthError(GraniteError):
    """Authentication or credential failure."""

class GraniteRateLimitError(GraniteError):
    """Rate limit or quota exceeded."""

class GraniteTimeoutError(GraniteError):
    """Request timed out."""


# ── Generation parameters ─────────────────────────────────────────────────────
# TIME_LIMIT is a per-request server-side timeout (ms) supported by the IBM SDK
# (GenTextParamsMetaNames.TIME_LIMIT).  It tells the IBM endpoint to abort
# generation rather than leaving the request open indefinitely.  It acts as a
# second layer of protection alongside the asyncio.wait_for wrapper.

def _make_params(
    max_new_tokens: int = 1024,
    min_new_tokens: int = 50,
    time_limit_ms: int = 60_000,
) -> dict[str, Any]:
    return {
        "decoding_method": "greedy",
        "max_new_tokens": max_new_tokens,
        "min_new_tokens": min_new_tokens,
        "repetition_penalty": 1.1,
        "time_limit": time_limit_ms,   # IBM SDK: GenTextParamsMetaNames.TIME_LIMIT
    }


# Pre-built parameter sets (time_limit overridden at client init from settings)
DEFAULT_PARAMS:     dict[str, Any] = _make_params(max_new_tokens=1024)
EVAL_PARAMS:        dict[str, Any] = _make_params(max_new_tokens=800)
ROADMAP_PARAMS:     dict[str, Any] = _make_params(max_new_tokens=1200)
# Question generation needs more tokens: 5 questions × ~250 tokens/question = 1250 min.
# 1800 tokens gives headroom for 10 questions with full sample_answer + key_points.
QUESTION_GEN_PARAMS: dict[str, Any] = _make_params(max_new_tokens=1800, min_new_tokens=100)


def _params_with_limit(base: dict[str, Any], time_limit_ms: int) -> dict[str, Any]:
    """Return a copy of base params with the given time_limit_ms injected."""
    return {**base, "time_limit": time_limit_ms}


# ── Client ────────────────────────────────────────────────────────────────────

class GraniteClient:
    """
    Thin wrapper around ibm_watsonx_ai.foundation_models.ModelInference.

    The model ID is read from GRANITE_MODEL_ID in backend/.env.
    Default: meta-llama/llama-3-3-70b-instruct (Llama 3.3 70B Instruct).
    Change GRANITE_MODEL_ID to any model accessible in your watsonx.ai project.

    Usage (FastAPI):
        client = get_granite_client()
        result = await client.generate_async(prompt)
        result = await client.generate_async(prompt, params=ROADMAP_PARAMS)
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._model_id = settings.granite_model_id
        self._time_limit_ms = settings.granite_time_limit_ms
        self._model: Any = None  # lazy — created on first call
        self._settings = settings

    def _get_model(self) -> Any:
        """
        Lazy-initialise ModelInference.
        IBM SDK import is slow (~1 s); deferred so startup stays fast.

        validate=False is passed so the SDK skips its internal get_model_specs()
        network call during construction.  We perform our own explicit model
        availability check immediately after (see _check_model_available) so
        we can surface a clear, actionable error message instead of a buried
        WMLClientError with the type name only.
        """
        if self._model is not None:
            return self._model

        from ibm_watsonx_ai import Credentials
        from ibm_watsonx_ai.foundation_models import ModelInference

        s = self._settings
        if not s.watsonx_configured:
            raise GraniteAuthError(
                "IBM watsonx.ai credentials are not configured. "
                "Set WATSONX_API_KEY and WATSONX_PROJECT_ID in backend/.env"
            )

        # Build default params with the configured TIME_LIMIT
        init_params = _params_with_limit(DEFAULT_PARAMS, self._time_limit_ms)

        try:
            creds = Credentials(url=s.watsonx_url, api_key=s.watsonx_api_key)
            self._model = ModelInference(
                model_id=self._model_id,
                credentials=creds,
                project_id=s.watsonx_project_id,
                params=init_params,
                validate=False,   # we do our own check below for a clearer error
            )
        except Exception as exc:
            self._model = None   # ensure not partially initialised
            self._classify_init_error(exc, s)

        # ── Explicit model availability check ────────────────────────────────
        # This runs after the client is wired up, so any error here is about
        # model access — not about connectivity or auth.
        self._check_model_available()

        logger.info(
            "✅ GraniteClient ready — model: %s  url: %s  time_limit: %dms",
            self._model_id,
            s.watsonx_url,
            self._time_limit_ms,
        )
        return self._model

    def _classify_init_error(self, exc: Exception, s: Any) -> None:
        """
        Convert an SDK init-time exception into a typed GraniteError.
        Logs the full SDK message at ERROR level for server-side diagnosis
        without ever logging the API key, token, or project ID value.
        """
        msg = str(exc)
        # Safe to log: WMLClientError messages contain model names and error
        # codes, not credentials.  We redact any substring that looks like
        # the API key or project ID just in case.
        safe_msg = msg
        for secret in (s.watsonx_api_key, s.watsonx_project_id):
            if secret and len(secret) > 8:
                safe_msg = safe_msg.replace(secret, "***REDACTED***")
        logger.error(
            "GraniteClient init failed (%s): %s",
            type(exc).__name__,
            safe_msg,
        )
        msg_lower = msg.lower()
        # model_not_accessible (HTTP 401) means the account plan does not include
        # this model — it is NOT an API-key / credential failure.  Must be checked
        # before the generic "401" branch below.
        if "model_not_accessible" in msg_lower or "not accessible" in msg_lower:
            raise GraniteError(
                f"Model '{self._model_id}' is not accessible under the current "
                "IBM Cloud plan.  Check GRANITE_MODEL_ID in backend/.env and "
                "ensure the model is available in your watsonx.ai project "
                "(watsonx.ai → project → Manage → Services & integrations → "
                "Foundation Models)."
            ) from None
        if "401" in msg or "authentication" in msg_lower or "apikey" in msg_lower:
            raise GraniteAuthError(
                "IBM watsonx.ai authentication failed. "
                "Verify WATSONX_API_KEY and WATSONX_PROJECT_ID in backend/.env"
            ) from None
        if "url" in msg_lower and ("invalid" in msg_lower or "not provided" in msg_lower):
            raise GraniteError(
                f"IBM watsonx.ai URL is invalid or unrecognised: {s.watsonx_url}. "
                "Check WATSONX_URL in backend/.env."
            ) from None
        raise GraniteError(
            f"Failed to initialise IBM watsonx.ai client: {type(exc).__name__}: {safe_msg}"
        ) from None

    def _check_model_available(self) -> None:
        """
        Verify that GRANITE_MODEL_ID is in the list of models available to
        this project.  Raises GraniteError with a clear, actionable message
        listing available models if the configured model is not accessible.

        This is called once after successful client init.  Result is not
        cached because the same GraniteClient instance may be reused across
        requests — if this raises, the caller sets self._model = None so the
        next request will retry.
        """
        try:
            specs = self._model._client.foundation_models.get_model_specs()
            available = [r["model_id"] for r in specs.get("resources", [])]
        except Exception as exc:
            safe_msg = str(exc)
            # Redact credentials from any unexpected error
            for secret in (self._settings.watsonx_api_key, self._settings.watsonx_project_id):
                if secret and len(secret) > 8:
                    safe_msg = safe_msg.replace(secret, "***REDACTED***")
            logger.error("get_model_specs() failed: %s: %s", type(exc).__name__, safe_msg)
            # 401 / auth failures during model listing
            if "401" in safe_msg or "unauthorized" in safe_msg.lower():
                raise GraniteAuthError(
                    "IBM watsonx.ai authentication failed while listing available models. "
                    "Verify WATSONX_API_KEY and WATSONX_PROJECT_ID in backend/.env"
                ) from None
            raise GraniteError(
                f"Could not retrieve model list from IBM watsonx.ai: {type(exc).__name__}: {safe_msg}"
            ) from None

        if self._model_id not in available:
            # Safe to surface: available list contains only model ID strings
            self._model = None   # prevent partially-ready state
            raise GraniteError(
                f"Model '{self._model_id}' is not available in this watsonx.ai project. "
                f"Available models: {available}. "
                "Set GRANITE_MODEL_ID in backend/.env to one of the available model IDs above, "
                "or open watsonx.ai → your project → Manage → Services & integrations → "
                "Foundation Models to add more models."
            )

    # ── Retry decorator ───────────────────────────────────────────────────────

    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(GraniteRateLimitError),
        before_sleep=before_sleep_log(logger, logging.WARNING),
    )
    def _generate_sync(self, prompt: str, params: dict[str, Any] | None = None) -> str:
        """
        Synchronous generate call — runs inside asyncio.to_thread().
        If `params` is None, uses DEFAULT_PARAMS with TIME_LIMIT injected.
        """
        model = self._get_model()
        # Ensure TIME_LIMIT is always present — even when caller passes None
        effective_params = _params_with_limit(
            params if params is not None else DEFAULT_PARAMS,
            self._time_limit_ms,
        )
        try:
            response = model.generate(prompt=prompt, params=effective_params)
            # SDK returns: {"results": [{"generated_text": "...", ...}], ...}
            results = response.get("results", [])
            if not results:
                raise GraniteError("Granite returned an empty results list.")
            text = results[0].get("generated_text", "").strip()
            if not text:
                raise GraniteError("Granite returned an empty generated_text.")
            return text
        except GraniteError:
            raise
        except Exception as exc:
            msg = str(exc).lower()
            if "429" in msg or "rate limit" in msg or "too many requests" in msg:
                raise GraniteRateLimitError("IBM watsonx.ai rate limit reached. Retrying…") from exc
            # model_not_accessible: plan/entitlement issue, not an API-key failure
            if "model_not_accessible" in msg or "not accessible" in msg:
                raise GraniteError(
                    f"Model '{self._model_id}' is not accessible under the current "
                    "IBM Cloud plan.  Check GRANITE_MODEL_ID in backend/.env."
                ) from None
            if "401" in msg or "403" in msg or "unauthorized" in msg:
                raise GraniteAuthError(
                    "IBM watsonx.ai authentication failed during generation."
                ) from None
            if "timeout" in msg or "timed out" in msg:
                raise GraniteTimeoutError("IBM watsonx.ai request timed out.") from exc
            raise GraniteError(f"Granite generation failed: {type(exc).__name__}") from exc

    async def generate_async(
        self, prompt: str, params: dict[str, Any] | None = None
    ) -> str:
        """
        Async wrapper — runs synchronous SDK call in a thread pool with an
        explicit timeout (GENERATION_TIMEOUT_SECONDS).

        Raises GraniteTimeoutError if the IBM endpoint does not respond in time.
        """
        try:
            return await asyncio.wait_for(
                asyncio.to_thread(self._generate_sync, prompt, params),
                timeout=GENERATION_TIMEOUT_SECONDS,
            )
        except asyncio.TimeoutError:
            raise GraniteTimeoutError(
                f"IBM watsonx.ai request timed out after {GENERATION_TIMEOUT_SECONDS}s. "
                "The service may be temporarily unavailable. Please try again."
            )


# ── Singleton ─────────────────────────────────────────────────────────────────

@lru_cache(maxsize=1)
def get_granite_client() -> GraniteClient:
    """Return a cached GraniteClient singleton."""
    return GraniteClient()
