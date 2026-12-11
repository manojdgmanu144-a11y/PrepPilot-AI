
"""
ChromaDB vector store for PrepPilot AI.

Active collection:
    preppilot_knowledge_minilm

Legacy collection:
    preppilot_knowledge

The legacy collection is preserved. Its documents and metadata
can be copied into the new collection and re-embedded using the
configured local embedding model.

This avoids mixing vectors from different embedding models.
"""

from __future__ import annotations

import asyncio
import logging
import os
import platform
import threading
import time
from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import get_settings
from app.ingestion.chunker import DocumentChunk

logger = logging.getLogger(__name__)

COLLECTION_NAME = "preppilot_knowledge_minilm"
LEGACY_COLLECTION_NAME = "preppilot_knowledge"


class PrepPilotEmbeddingFunction:
    """
    Custom ChromaDB embedding function.

    ChromaDB uses this function for both document and query
    embeddings.
    """

    def __init__(self) -> None:
        self._provider = None
        self._provider_lock = threading.Lock()

    def _get_provider(self):
        if self._provider is None:
            with self._provider_lock:
                if self._provider is None:
                    from app.ai.embeddings import get_embedding_provider

                    self._provider = get_embedding_provider()

        return self._provider

    def __call__(self, input: list[str]) -> list[list[float]]:
        return self._get_provider().embed_texts(input)


class VectorStore:
    """Persistent ChromaDB vector store."""

    def __init__(self, persist_path: str) -> None:
        logger.info("[VECTOR_STORE] Starting ChromaDB initialization.")

        logger.info(
            "[VECTOR_STORE] Runtime: Python=%s, Platform=%s, Architecture=%s",
            platform.python_version(),
            platform.platform(),
            platform.machine(),
        )

        logger.info(
            "[VECTOR_STORE] Persistence path: %s | Exists: %s",
            persist_path,
            os.path.isdir(persist_path),
        )

        try:
            logger.info("[VECTOR_STORE] Creating PersistentClient.")
            client_start = time.perf_counter()

            self._client = chromadb.PersistentClient(
                path=persist_path,
                settings=ChromaSettings(
                    anonymized_telemetry=False,
                ),
            )

            logger.info(
                "[VECTOR_STORE] PersistentClient created successfully in %.2f seconds.",
                time.perf_counter() - client_start,
            )

            self._ef = PrepPilotEmbeddingFunction()

            logger.info(
                "[VECTOR_STORE] Opening collection: %s",
                COLLECTION_NAME,
            )

            self._collection = self._client.get_or_create_collection(
                name=COLLECTION_NAME,
                embedding_function=self._ef,
                metadata={"hnsw:space": "cosine"},
            )

            logger.info("[VECTOR_STORE] Collection opened.")

            count = self._collection.count()

            logger.info(
                "[VECTOR_STORE] Initialization complete. "
                "Collection=%s, documents=%d",
                COLLECTION_NAME,
                count,
            )

            # Legacy migration is intentionally disabled during startup.
            # self._migrate_legacy_collection()

        except Exception:
            logger.exception("[VECTOR_STORE] Initialization failed.")
            raise

    def _migrate_legacy_collection(self) -> None:
        """
        Copy existing documents from the old collection.

        Original documents and metadata are retained.
        The new collection generates fresh local embeddings.
        The old collection is never deleted.
        """

        try:
            old_collection = self._client.get_collection(
                name=LEGACY_COLLECTION_NAME,
            )
        except Exception:
            logger.info(
                "No legacy collection '%s' found. Migration skipped.",
                LEGACY_COLLECTION_NAME,
            )
            return

        old_count = old_collection.count()

        if old_count == 0:
            logger.info("Legacy collection is empty. Migration skipped.")
            return

        logger.info(
            "Checking legacy collection migration: %d documents found.",
            old_count,
        )

        batch_size = 50
        migrated = 0
        skipped = 0

        for offset in range(0, old_count, batch_size):
            old_data = old_collection.get(
                limit=batch_size,
                offset=offset,
                include=["documents", "metadatas"],
            )

            ids = old_data.get("ids", [])
            documents = old_data.get("documents", [])
            metadatas = old_data.get("metadatas", [])

            if not ids or not documents:
                continue

            existing = self._collection.get(
                ids=ids,
                include=[],
            )

            existing_ids = set(existing.get("ids", []))

            new_ids = []
            new_documents = []
            new_metadatas = []

            for index, document_id in enumerate(ids):
                if document_id in existing_ids:
                    skipped += 1
                    continue

                document = documents[index]

                if not document:
                    continue

                metadata = (
                    metadatas[index]
                    if index < len(metadatas) and metadatas[index]
                    else {"source": "legacy_migration"}
                )

                new_ids.append(document_id)
                new_documents.append(document)
                new_metadatas.append(metadata)

            if new_ids:
                self._collection.add(
                    ids=new_ids,
                    documents=new_documents,
                    metadatas=new_metadatas,
                )

                migrated += len(new_ids)

        logger.info(
            "Legacy migration finished. Migrated: %d, Already present: %d, "
            "New collection total: %d.",
            migrated,
            skipped,
            self._collection.count(),
        )

    def add_chunks(
        self,
        chunks: list[DocumentChunk],
        batch_size: int = 50,
    ) -> dict[str, int]:
        """Add document chunks while skipping existing IDs."""

        if not chunks:
            return {"added": 0, "skipped": 0}

        all_ids = [chunk.chunk_id for chunk in chunks]

        existing = self._collection.get(
            ids=all_ids,
            include=[],
        )

        existing_ids = set(existing.get("ids", []))

        new_chunks = [
            chunk
            for chunk in chunks
            if chunk.chunk_id not in existing_ids
        ]

        skipped = len(chunks) - len(new_chunks)
        added = 0

        for index in range(0, len(new_chunks), batch_size):
            batch = new_chunks[index:index + batch_size]

            self._collection.add(
                ids=[chunk.chunk_id for chunk in batch],
                documents=[chunk.text for chunk in batch],
                metadatas=[chunk.to_metadata() for chunk in batch],
            )

            added += len(batch)

        logger.info(
            "VectorStore add completed. Added: %d, skipped: %d.",
            added,
            skipped,
        )

        return {
            "added": added,
            "skipped": skipped,
        }

    def delete_source(self, source: str) -> int:
        """Delete chunks belonging to a particular source."""

        result = self._collection.get(
            where={"source": source},
            include=[],
        )

        ids = result.get("ids", [])

        if ids:
            self._collection.delete(ids=ids)

        logger.info(
            "Deleted %d chunks from source '%s'.",
            len(ids),
            source,
        )

        return len(ids)

    def query(
        self,
        query_text: str,
        n_results: int = 5,
        where: dict | None = None,
    ) -> list[dict[str, Any]]:
        """Search documents using local semantic embeddings."""

        count = self._collection.count()

        if count == 0:
            return []

        n_results = min(n_results, count)

        kwargs: dict[str, Any] = {
            "query_texts": [query_text],
            "n_results": n_results,
            "include": [
                "documents",
                "metadatas",
                "distances",
            ],
        }

        if where:
            kwargs["where"] = where

        result = self._collection.query(**kwargs)

        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

        hits = []

        for document, metadata, distance in zip(
            documents,
            metadatas,
            distances,
        ):
            relevance = max(
                0.0,
                1.0 - (distance / 2.0),
            )

            hits.append(
                {
                    "text": document,
                    "metadata": metadata,
                    "distance": distance,
                    "relevance_score": round(relevance, 4),
                }
            )

        return hits

    def stats(self) -> dict[str, Any]:
        """Return collection statistics with diagnostic logging."""

        started = time.perf_counter()

        try:
            logger.info("[VECTOR_STATS] Starting collection count.")

            count = self._collection.count()

            logger.info(
                "[VECTOR_STATS] Collection count completed: %d",
                count,
            )

            sources: dict[str, int] = {}

            if count > 0:
                logger.info("[VECTOR_STATS] Reading collection metadata.")

                result = self._collection.get(
                    include=["metadatas"],
                    limit=min(count, 2000),
                )

                logger.info("[VECTOR_STATS] Metadata retrieval completed.")

                for metadata in result.get("metadatas", []):
                    metadata = metadata or {}
                    source = metadata.get("source", "unknown")

                    sources[source] = sources.get(source, 0) + 1

            elapsed = time.perf_counter() - started

            logger.info(
                "[VECTOR_STATS] Completed successfully in %.3f seconds.",
                elapsed,
            )

            return {
                "total_chunks": count,
                "collection_name": COLLECTION_NAME,
                "embedding_provider": "local",
                "embedding_model": "all-MiniLM-L6-v2",
                "chunks_by_source": sources,
            }

        except Exception:
            logger.exception("[VECTOR_STATS] Statistics retrieval failed.")
            raise


# Thread-safe VectorStore singleton.
_vector_store_instance: VectorStore | None = None
_vector_store_lock = threading.Lock()


def get_vector_store() -> VectorStore:
    """Return one shared, thread-safe vector store instance."""

    global _vector_store_instance

    if _vector_store_instance is None:
        with _vector_store_lock:
            if _vector_store_instance is None:
                settings = get_settings()

                logger.info("[VECTOR_STORE] Initializing singleton.")

                _vector_store_instance = VectorStore(
                    persist_path=settings.chroma_persist_path,
                )

    return _vector_store_instance


async def add_chunks_async(
    chunks: list[DocumentChunk],
) -> dict[str, int]:
    store = get_vector_store()

    return await asyncio.to_thread(
        store.add_chunks,
        chunks,
    )


async def query_async(
    query_text: str,
    n_results: int = 5,
    where: dict | None = None,
) -> list[dict[str, Any]]:
    store = get_vector_store()

    return await asyncio.to_thread(
        store.query,
        query_text,
        n_results,
        where,
    )


async def get_stats_async() -> dict[str, Any]:
    started = time.perf_counter()

    logger.info("[VECTOR_STATS] Async stats request received.")

    def _load_and_get_stats() -> dict[str, Any]:
        logger.info("[VECTOR_STATS] Getting VectorStore instance.")

        store = get_vector_store()

        logger.info("[VECTOR_STATS] VectorStore instance obtained.")

        return store.stats()

    try:
        result = await asyncio.to_thread(_load_and_get_stats)

        elapsed = time.perf_counter() - started

        logger.info(
            "[VECTOR_STATS] Async stats request completed in %.3f seconds.",
            elapsed,
        )

        return result

    except Exception:
        logger.exception("[VECTOR_STATS] Async stats request failed.")
        raise
