
"""
Knowledge Base API endpoints.

POST /api/v1/knowledge/ingest     — Ingest all knowledge base documents into ChromaDB
POST /api/v1/knowledge/search     — Semantic search over the knowledge base
GET  /api/v1/knowledge/stats      — Collection statistics
"""
from __future__ import annotations

import logging
import time


from fastapi import APIRouter, HTTPException, status

from app.schemas.knowledge_schemas import (
    IngestRequest, IngestResponse, IngestDetail,
    KnowledgeSearchRequest, KnowledgeSearchResponse,
    KnowledgeSearchResult, SourceCitation,
    KnowledgeStatsResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/knowledge", tags=["knowledge"])

_MOCK_WARNING = (
    "⚠️ MOCK MODE: AI_MOCK_MODE=true. "
    "Knowledge base ingestion and search work independently of AI_MOCK_MODE — "
    "the vector store uses local sentence-transformers embeddings in development."
)


@router.post(
    "/ingest",
    response_model=IngestResponse,
    summary="Ingest knowledge base documents into ChromaDB",
)
async def ingest_knowledge_base(payload: IngestRequest) -> IngestResponse:
    """
    Reads all .md/.txt files from the knowledge base directory,
    chunks them, embeds them, and stores in ChromaDB.
    Skips already-indexed documents unless force_reingest=true.
    """
    try:
        from app.ingestion.ingest import ingest_all
        result = await ingest_all(force_reingest=payload.force_reingest)
    except Exception as exc:
        logger.error("Ingestion failed: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Knowledge base ingestion failed: {exc}",
        )

    details = [
        IngestDetail(
            file=d.get("file", ""),
            source=d.get("source", ""),
            topic=d.get("topic", ""),
            chunks_added=d.get("chunks_added", 0),
            chunks_skipped=d.get("chunks_skipped", 0),
        )
        for d in result.get("details", [])
    ]

    total_added = result.get("total_chunks_added", 0)
    message = (
        f"Ingestion complete: {total_added} chunks added, "
        f"{result.get('total_chunks_skipped', 0)} skipped across "
        f"{result.get('files_processed', 0)} files."
    )

    if result.get("errors"):
        message += f" {len(result['errors'])} error(s) occurred."

    return IngestResponse(
        files_processed=result.get("files_processed", 0),
        total_chunks_added=result.get("total_chunks_added", 0),
        total_chunks_skipped=result.get("total_chunks_skipped", 0),
        details=details,
        errors=result.get("errors", []),
        message=message,
    )


@router.post(
    "/search",
    response_model=KnowledgeSearchResponse,
    summary="Semantic search over the knowledge base",
)
async def search_knowledge_base(
    payload: KnowledgeSearchRequest,
) -> KnowledgeSearchResponse:
    try:
        from app.services.rag_service import retrieve_context

        logger.info(
            "[KNOWLEDGE_SEARCH] Starting retrieval for query: %r",
            payload.query,
        )

        result = await retrieve_context(
            query=payload.query,
            job_role=payload.job_role,
            question_type=payload.question_type,
            n_results=payload.n_results,
        )

        logger.info(
            "[KNOWLEDGE_SEARCH] Initial retrieval completed. grounded=%s",
            result.get("retrieval_grounded", False),
        )

    except Exception as exc:
        logger.exception("[KNOWLEDGE_SEARCH] Initial retrieval failed.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {exc}",
        ) from exc

    # Also get the raw hits for the response.
    hits = []

    if result.get("retrieval_grounded"):
        try:
            from app.ai.vector_store import query_async
            from app.services.rag_service import _build_where_filter

            where = _build_where_filter(
                payload.job_role,
                payload.question_type,
            )

            logger.info(
                "[KNOWLEDGE_SEARCH] Fetching raw hits. n_results=%s, filter=%s",
                payload.n_results,
                where,
            )

            raw_hits = await query_async(
                payload.query,
                n_results=payload.n_results,
                where=where,
            )

            hits = [
                KnowledgeSearchResult(
                    text=h["text"],
                    metadata=h["metadata"],
                    relevance_score=h["relevance_score"],
                )
                for h in raw_hits
            ]

            logger.info(
                "[KNOWLEDGE_SEARCH] Raw search completed. hits=%d",
                len(hits),
            )

        except Exception:
            # Preserve graceful degradation, but never hide the real error.
            logger.exception(
                "[KNOWLEDGE_SEARCH] Raw hit retrieval failed. "
                "Returning available retrieval metadata."
            )

    sources = [
        SourceCitation(
            title=s.get("title", ""),
            topic=s.get("topic", ""),
            source=s.get("source", ""),
            relevance_score=s.get("relevance_score", 0.0),
        )
        for s in result.get("sources", [])
    ]

    return KnowledgeSearchResponse(
        query=payload.query,
        results=hits,
        sources=sources,
        total_results=len(hits),
        retrieval_grounded=result.get("retrieval_grounded", False),
        embedding_provider=result.get("embedding_provider", "unknown"),
    )


@router.get(
    "/stats",
    response_model=KnowledgeStatsResponse,
    summary="Knowledge base statistics",
)
async def knowledge_stats() -> KnowledgeStatsResponse:
    started_at = time.perf_counter()

    logger.info("[KNOWLEDGE_STATS] Request received")

    try:
        logger.info("[KNOWLEDGE_STATS] Importing vector store stats function")

        from app.ai.vector_store import get_stats_async

        logger.info("[KNOWLEDGE_STATS] Calling get_stats_async")

        stats = await get_stats_async()

        logger.info(
            "[KNOWLEDGE_STATS] Vector stats retrieved: total_chunks=%s",
            stats.get("total_chunks", 0),
        )

        response = KnowledgeStatsResponse(
            total_chunks=stats.get("total_chunks", 0),
            collection_name=stats.get("collection_name", ""),
            chunks_by_source=stats.get("chunks_by_source", {}),
            knowledge_base_ready=stats.get("total_chunks", 0) > 0,
        )

        elapsed = time.perf_counter() - started_at

        logger.info(
            "[KNOWLEDGE_STATS] Request completed successfully in %.3f seconds",
            elapsed,
        )

        return response

    except Exception as exc:
        elapsed = time.perf_counter() - started_at

        logger.exception(
            "[KNOWLEDGE_STATS] Request failed after %.3f seconds: %s",
            elapsed,
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Could not retrieve stats: {exc}",
        ) from exc
