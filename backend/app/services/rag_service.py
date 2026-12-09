"""
RAG Retrieval Service — the core of the RAG pipeline.

Workflow:
1. Accept a query (interview topic, question, job role context).
2. Build a retrieval query from the candidate's context.
3. Query ChromaDB for relevant chunks (filtered by job_role and category).
4. Rank and deduplicate results.
5. Return structured retrieval context with source citations.

The retrieved context is then passed to Granite for grounded generation.

Phase 3 improvements:
- Role slug normalisation (accepts "Python Developer" → "python_developer")
- Broader role aliases (junior/senior prefixes, compound role names)
- Two-stage retrieval: role-specific first, then all-role fallback
- Topic-hint query boosting for better semantic precision
- Relevance threshold lowered slightly to avoid empty context on valid queries
"""
from __future__ import annotations
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# Minimum cosine-similarity relevance score to include a chunk.
# MiniLM cosine distance → relevance = 1 - (distance / 2).
# 0.20 is permissive enough to catch relevant chunks while excluding noise.
MIN_RELEVANCE = 0.20
# 1600 chars ≈ 400 tokens for RAG context.
# This leaves the output budget untouched for ibm/granite-4-h-small (~4096 token window).
# granite_prompts.py truncates to 1500 chars; we retrieve slightly more so the
# prompt builder can trim naturally rather than cutting mid-sentence here.
MAX_CONTEXT_CHARS = 1600


# ── Role→KB source mapping ────────────────────────────────────────────────────
# Maps normalised role slugs to the job_role metadata value stored in ChromaDB.

ROLE_TO_KB_FILTER: dict[str, str] = {
    # Python
    "python_developer":         "python_developer",
    "python_engineer":          "python_developer",
    "python":                   "python_developer",
    # Java / Software
    "java_developer":           "software_developer",
    "java_engineer":            "software_developer",
    "software_developer":       "software_developer",
    "software_engineer":        "software_developer",
    "backend_developer":        "software_developer",
    "backend_engineer":         "software_developer",
    "full_stack_developer":     "software_developer",
    "fullstack_developer":      "software_developer",
    # Data
    "data_analyst":             "data_analyst",
    "data_scientist":           "data_analyst",
    "business_analyst":         "data_analyst",
    # AI/ML
    "ai_ml_engineer":           "ai_ml_engineer",
    "machine_learning_engineer":"ai_ml_engineer",
    "ml_engineer":              "ai_ml_engineer",
    "data_engineer":            "ai_ml_engineer",
}

# Strip common seniority prefixes so "senior_python_developer" → "python_developer"
_SENIORITY_PREFIX_RE = re.compile(
    r"^(?:senior|junior|lead|principal|staff|associate)_"
)

CATEGORY_FILTER: dict[str, list[str]] = {
    "technical":   ["technical", "general"],
    "behavioural": ["behavioural", "general"],
    "hr":          ["hr", "general"],
    "project":     ["technical", "general"],
}


def _resolve_role_source(job_role: str) -> str | None:
    """
    Map a job role slug to the matching job_role metadata value in ChromaDB.

    Returns None if no specific mapping exists (falls back to "all" docs).
    """
    slug = job_role.strip().lower()
    # Direct match
    if slug in ROLE_TO_KB_FILTER:
        return ROLE_TO_KB_FILTER[slug]
    # Strip seniority prefix and retry
    trimmed = _SENIORITY_PREFIX_RE.sub("", slug)
    if trimmed != slug and trimmed in ROLE_TO_KB_FILTER:
        return ROLE_TO_KB_FILTER[trimmed]
    return None


def _build_where_filter(job_role: str, question_type: str) -> dict | None:
    """Build a ChromaDB metadata WHERE filter for role and category."""
    role_source = _resolve_role_source(job_role)
    categories = CATEGORY_FILTER.get(question_type, ["general"])

    # job_role filter: match role-specific OR generic "all" docs
    role_filter: dict
    if role_source:
        role_filter = {"$or": [{"job_role": role_source}, {"job_role": "all"}]}
    else:
        role_filter = {"job_role": "all"}

    # category filter
    if len(categories) == 1:
        cat_filter = {"category": categories[0]}
    else:
        cat_filter = {"$or": [{"category": c} for c in categories]}

    return {"$and": [role_filter, cat_filter]}


def _build_role_specific_filter(job_role: str) -> dict | None:
    """
    Return a filter that selects ONLY role-specific chunks (not "all").
    Used for the first stage of two-stage retrieval.
    Returns None if the role has no specific KB source.
    """
    role_source = _resolve_role_source(job_role)
    if not role_source:
        return None
    return {"job_role": role_source}


async def retrieve_context(
    *,
    query: str,
    job_role: str = "software_developer",
    question_type: str = "technical",
    n_results: int = 6,
    topic_hint: str | None = None,
) -> dict[str, Any]:
    """
    Retrieve relevant knowledge base chunks for a given query.

    Uses two-stage retrieval for role-specific roles:
      Stage 1: Role-specific chunks only (high precision)
      Stage 2: If stage 1 returns fewer than 2 usable results, broaden to
               role + "all" chunks (the standard filter)

    Returns:
        {
            "context_text": str,              # formatted context for Granite prompt
            "sources": [{title, topic, source, relevance_score}],
            "chunks_retrieved": int,
            "chunks_used": int,
            "retrieval_grounded": bool,
            "embedding_provider": str,
        }
    """
    from app.ai.vector_store import query_async
    from app.ai.embeddings import get_embedding_provider

    # Build a semantically rich query that includes topic, role, and type
    role_display = job_role.replace("_", " ")
    if topic_hint:
        full_query = (
            f"{topic_hint} {question_type} interview questions "
            f"for {role_display} developer"
        )
    else:
        full_query = (
            f"{query} {role_display} {question_type} interview preparation"
        )

    logger.debug(
        "RAG retrieve_context: job_role=%s question_type=%s query=%r",
        job_role, question_type, full_query[:100],
    )

    # Stage 1: role-specific filter (highest precision)
    role_only_filter = _build_role_specific_filter(job_role)
    standard_filter = _build_where_filter(job_role, question_type)

    hits: list[dict] = []

    if role_only_filter:
        try:
            role_hits = await query_async(full_query, n_results=n_results, where=role_only_filter)
            role_relevant = [h for h in role_hits if h["relevance_score"] >= MIN_RELEVANCE]
            if len(role_relevant) >= 2:
                # Enough role-specific results — use stage 1 only
                hits = role_relevant
                logger.info(
                    "RAG stage-1 (role-specific): %d/%d chunks above threshold for '%s'",
                    len(role_relevant), len(role_hits), job_role,
                )
        except Exception as exc:
            logger.warning("RAG stage-1 query failed: %s", exc)

    # Stage 2: standard (role + "all") filter if stage 1 gave < 2 results
    if len(hits) < 2:
        try:
            broad_hits = await query_async(full_query, n_results=n_results, where=standard_filter)
            broad_relevant = [h for h in broad_hits if h["relevance_score"] >= MIN_RELEVANCE]
            if broad_relevant:
                # Merge: keep role-specific hits first, then fill from broad results
                seen_ids = {h["metadata"].get("chunk_id") for h in hits}
                for h in broad_relevant:
                    if h["metadata"].get("chunk_id") not in seen_ids:
                        hits.append(h)
                        seen_ids.add(h["metadata"].get("chunk_id"))
                logger.info(
                    "RAG stage-2 (broad): %d/%d chunks above threshold for '%s'",
                    len(broad_relevant), len(broad_hits), job_role,
                )
        except Exception as exc:
            logger.warning("RAG stage-2 query failed: %s — returning empty context", exc)
            return _empty_context()

    if not hits:
        logger.info(
            "No chunks above relevance threshold (%.2f) for query: %s",
            MIN_RELEVANCE, full_query[:80],
        )
        return _empty_context()

    # Sort by relevance descending and deduplicate by chunk_id
    hits.sort(key=lambda h: h["relevance_score"], reverse=True)

    seen_chunk_ids: set[str] = set()
    context_parts: list[str] = []
    sources: list[dict] = []
    total_chars = 0

    for hit in hits:
        chunk_id = hit["metadata"].get("chunk_id", "")
        if chunk_id in seen_chunk_ids:
            continue
        seen_chunk_ids.add(chunk_id)

        text = hit["text"]
        if total_chars + len(text) > MAX_CONTEXT_CHARS:
            remaining = MAX_CONTEXT_CHARS - total_chars
            if remaining > 150:
                text = text[:remaining] + "…"
            else:
                break

        context_parts.append(text)
        total_chars += len(text)

        meta = hit["metadata"]
        sources.append({
            "title": meta.get("title", "Knowledge Base"),
            "topic": meta.get("topic", ""),
            "source": meta.get("source", ""),
            "relevance_score": hit["relevance_score"],
        })

    if not context_parts:
        return _empty_context()

    # Format context with attribution headers for Granite
    context_text = "\n\n---\n\n".join(
        f"[Source: {s['title']} | Topic: {s['topic']}]\n{text}"
        for text, s in zip(context_parts, sources)
    )

    provider = get_embedding_provider()

    return {
        "context_text": context_text,
        "sources": sources,
        "chunks_retrieved": len(hits),
        "chunks_used": len(context_parts),
        "retrieval_grounded": True,
        "embedding_provider": provider.provider_name,
    }


def _empty_context() -> dict[str, Any]:
    return {
        "context_text": "",
        "sources": [],
        "chunks_retrieved": 0,
        "chunks_used": 0,
        "retrieval_grounded": False,
        "embedding_provider": "unknown",
    }
