"""
Ingestion pipeline — reads knowledge base documents, chunks them, embeds, and stores in ChromaDB.

Can be run:
  1. Via CLI:  python -m app.ingestion.ingest
  2. Via API:  POST /api/v1/knowledge/ingest  (triggers this module asynchronously)
"""
from __future__ import annotations
import logging
from pathlib import Path

from app.ingestion.chunker import chunk_file, DOCUMENT_METADATA

logger = logging.getLogger(__name__)

# Knowledge base root (all .md and .txt files under this directory)
KB_ROOT = Path(__file__).parent / "knowledge_base"


def get_all_kb_files() -> list[Path]:
    """Return all markdown and text files in the knowledge base directory tree."""
    files = list(KB_ROOT.rglob("*.md")) + list(KB_ROOT.rglob("*.txt"))
    return sorted(files)


async def ingest_all(force_reingest: bool = False) -> dict:
    """
    Ingest all knowledge base documents into the vector store.

    Args:
        force_reingest: If True, delete existing chunks and re-embed all documents.

    Returns:
        {
            "files_processed": int,
            "total_chunks_added": int,
            "total_chunks_skipped": int,
            "details": [{file, chunks_added, chunks_skipped}],
            "errors": [str],
        }
    """
    from app.ai.vector_store import get_vector_store

    store = get_vector_store()
    files = get_all_kb_files()

    if not files:
        logger.warning("No knowledge base files found in %s", KB_ROOT)
        return {
            "files_processed": 0,
            "total_chunks_added": 0,
            "total_chunks_skipped": 0,
            "details": [],
            "errors": ["No .md or .txt files found in knowledge base directory."],
        }

    total_added = 0
    total_skipped = 0
    details = []
    errors = []

    for file in files:
        source = file.stem
        try:
            if force_reingest:
                deleted = store.delete_source(source)
                logger.info("Force reingest: deleted %d chunks for '%s'", deleted, source)

            chunks = chunk_file(file)
            if not chunks:
                logger.warning("No chunks produced from '%s' — skipping", file.name)
                details.append({"file": file.name, "chunks_added": 0, "chunks_skipped": 0})
                continue

            result = store.add_chunks(chunks)
            total_added += result["added"]
            total_skipped += result["skipped"]
            details.append({
                "file": file.name,
                "source": source,
                "chunks_added": result["added"],
                "chunks_skipped": result["skipped"],
                "topic": DOCUMENT_METADATA.get(source, ("Unknown",))[0],
            })
            logger.info(
                "Ingested '%s': +%d chunks, %d skipped",
                file.name, result["added"], result["skipped"]
            )
        except Exception as exc:
            msg = f"Failed to ingest '{file.name}': {exc}"
            logger.error(msg, exc_info=True)
            errors.append(msg)

    return {
        "files_processed": len(files),
        "total_chunks_added": total_added,
        "total_chunks_skipped": total_skipped,
        "details": details,
        "errors": errors,
    }


async def ingest_single_file(file_path: Path, force_reingest: bool = False) -> dict:
    """Ingest a single file (used by the API for uploaded documents)."""
    from app.ai.vector_store import get_vector_store

    store = get_vector_store()
    source = file_path.stem

    if force_reingest:
        store.delete_source(source)

    chunks = chunk_file(file_path)
    if not chunks:
        return {"file": file_path.name, "chunks_added": 0, "chunks_skipped": 0, "error": "No chunks produced"}

    result = store.add_chunks(chunks)
    return {
        "file": file_path.name,
        "source": source,
        "chunks_added": result["added"],
        "chunks_skipped": result["skipped"],
    }


if __name__ == "__main__":
    import asyncio
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s — %(message)s")
    result = asyncio.run(ingest_all(force_reingest=False))
    print(f"\nIngestion complete:")
    print(f"  Files processed : {result['files_processed']}")
    print(f"  Chunks added    : {result['total_chunks_added']}")
    print(f"  Chunks skipped  : {result['total_chunks_skipped']}")
    if result["errors"]:
        print("  Errors:")
        for e in result["errors"]:
            print(f"    - {e}")
