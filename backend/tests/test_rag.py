"""
Tests for RAG pipeline: chunker, vector store, ingestion, retrieval, and API endpoints.
Tests run with an in-memory / temp ChromaDB collection — no persistent data left behind.
"""
from __future__ import annotations
import os
import tempfile
import pytest
from pathlib import Path
from httpx import AsyncClient


# ── Chunker unit tests ────────────────────────────────────────────────────────

def test_chunker_basic():
    from app.ingestion.chunker import chunk_text

    text = """# Test Document — PrepPilot AI Knowledge Base

## Section One

This is the first section. It contains important information about data structures.
Arrays, linked lists, and trees are fundamental data structures.

## Section Two

The second section covers algorithms. Sorting and searching are key topics.
Binary search runs in O(log n) time on a sorted array.
"""
    chunks = chunk_text(text, source="dsa")
    assert len(chunks) > 0
    for c in chunks:
        assert c.text
        assert c.source == "dsa"
        assert c.chunk_id.startswith("dsa_")
        assert c.total_chunks == len(chunks)
        assert c.topic == "Data Structures and Algorithms"


def test_chunker_metadata_registry():
    from app.ingestion.chunker import chunk_text, DOCUMENT_METADATA

    for source in DOCUMENT_METADATA:
        meta = DOCUMENT_METADATA[source]
        assert len(meta) == 3, f"Source {source} should have (topic, category, job_role)"
        topic, category, job_role = meta
        assert topic
        assert category in {"technical", "behavioural", "hr", "general"}
        assert job_role


def test_chunker_overlap():
    from app.ingestion.chunker import chunk_text

    # Create content large enough to produce multiple chunks
    para = "This is a paragraph about Python programming. " * 15
    text = "\n\n".join([para] * 10)
    chunks = chunk_text(text, source="python_developer", chunk_size=400, overlap=80)
    assert len(chunks) > 1
    # Verify chunk_id uniqueness
    ids = [c.chunk_id for c in chunks]
    assert len(ids) == len(set(ids))


def test_chunker_empty_text():
    from app.ingestion.chunker import chunk_text
    chunks = chunk_text("", source="dsa")
    assert chunks == []


def test_chunker_kb_files_exist():
    """Verify all knowledge base files exist."""
    from app.ingestion.ingest import get_all_kb_files
    files = get_all_kb_files()
    assert len(files) >= 8, f"Expected at least 8 KB files, found {len(files)}: {[f.name for f in files]}"


# ── Vector store tests (uses temp directory) ─────────────────────────────────

@pytest.fixture
def temp_vector_store(tmp_path):
    """Create a fresh VectorStore backed by a temporary directory."""
    from app.ai.vector_store import VectorStore
    store = VectorStore(persist_path=str(tmp_path))
    return store


def test_vector_store_add_and_query(temp_vector_store):
    from app.ingestion.chunker import chunk_text

    text = """# Python Data Structures

## Lists

Python lists are mutable sequences. They support indexing, slicing, and common operations.
Lists can hold any type. append() is O(1) amortised; insert() is O(n).

## Tuples

Tuples are immutable sequences. Used for fixed collections. Can be dictionary keys.
"""
    chunks = chunk_text(text, source="python_developer")
    result = temp_vector_store.add_chunks(chunks)
    assert result["added"] > 0
    assert result["skipped"] == 0

    # Query
    hits = temp_vector_store.query("difference between list and tuple", n_results=3)
    assert len(hits) > 0
    assert "relevance_score" in hits[0]
    assert 0.0 <= hits[0]["relevance_score"] <= 1.0
    assert "text" in hits[0]
    assert "metadata" in hits[0]


def test_vector_store_duplicate_skip(temp_vector_store):
    from app.ingestion.chunker import chunk_text

    text = "Python is a programming language. It supports OOP and functional paradigms."
    chunks = chunk_text(text, source="python_developer")

    r1 = temp_vector_store.add_chunks(chunks)
    r2 = temp_vector_store.add_chunks(chunks)  # Same chunks again

    assert r1["added"] > 0
    assert r2["added"] == 0
    assert r2["skipped"] == r1["added"]


def test_vector_store_delete_source(temp_vector_store):
    from app.ingestion.chunker import chunk_text

    text = "Database management systems store structured data. SQL is used to query databases."
    chunks = chunk_text(text, source="dbms")

    temp_vector_store.add_chunks(chunks)
    stats_before = temp_vector_store.stats()

    deleted = temp_vector_store.delete_source("dbms")
    assert deleted > 0

    stats_after = temp_vector_store.stats()
    assert stats_after["total_chunks"] < stats_before["total_chunks"]


def test_vector_store_empty_query(temp_vector_store):
    """Query on an empty collection should return empty list, not raise."""
    hits = temp_vector_store.query("what is a binary tree?", n_results=3)
    assert hits == []


def test_vector_store_stats(temp_vector_store):
    stats = temp_vector_store.stats()
    assert "total_chunks" in stats
    assert "collection_name" in stats
    assert "chunks_by_source" in stats
    assert stats["total_chunks"] == 0


# ── Ingestion pipeline tests ──────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_ingest_all():
    """Test ingesting the actual knowledge base documents."""
    import asyncio
    from app.ingestion.ingest import get_all_kb_files

    files = get_all_kb_files()
    assert len(files) >= 8

    # Test chunking all files (without writing to real ChromaDB)
    from app.ingestion.chunker import chunk_file
    total_chunks = 0
    for f in files:
        chunks = chunk_file(f)
        assert len(chunks) > 0, f"File {f.name} produced no chunks"
        total_chunks += len(chunks)

    assert total_chunks > 50, f"Expected > 50 chunks from KB, got {total_chunks}"


# ── API endpoint tests ────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_knowledge_stats_empty(client: AsyncClient):
    """Stats endpoint returns valid structure even when KB is empty."""
    response = await client.get("/api/v1/knowledge/stats")
    assert response.status_code == 200
    data = response.json()
    assert "total_chunks" in data
    assert "knowledge_base_ready" in data
    assert isinstance(data["chunks_by_source"], dict)


@pytest.mark.asyncio
async def test_knowledge_search_empty_kb(client: AsyncClient):
    """Search on empty KB returns valid empty response, not an error."""
    payload = {
        "query": "What is a binary tree?",
        "job_role": "software_developer",
        "question_type": "technical",
        "n_results": 5,
    }
    response = await client.post("/api/v1/knowledge/search", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "retrieval_grounded" in data
    assert isinstance(data["results"], list)
    assert isinstance(data["sources"], list)


@pytest.mark.asyncio
async def test_knowledge_search_invalid(client: AsyncClient):
    """Query too short → 422 validation error."""
    payload = {"query": "hi", "job_role": "software_developer", "question_type": "technical"}
    response = await client.post("/api/v1/knowledge/search", json=payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_rag_generate_mock(client: AsyncClient):
    """RAG generate in mock mode should work and return labelled mock data."""
    payload = {
        "target_role": "python_developer",
        "experience_level": "intermediate",
        "question_type": "technical",
        "skills": ["Python", "FastAPI"],
        "num_questions": 3,
        "use_rag": True,
    }
    response = await client.post("/api/v1/rag/generate", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["mock_mode"] is True
    assert data["mock_warning"] is not None
    assert "MOCK MODE" in data["mock_warning"]
    assert len(data["questions"]) > 0
    # In mock mode, retrieval_grounded should be False
    assert data["retrieval_grounded"] is False


@pytest.mark.asyncio
async def test_rag_generate_all_roles(client: AsyncClient):
    """RAG endpoint should work for all supported roles in mock mode."""
    roles = ["software_developer", "python_developer", "java_developer", "data_analyst", "ai_ml_engineer"]
    for role in roles:
        response = await client.post("/api/v1/rag/generate", json={
            "target_role": role,
            "experience_level": "beginner",
            "question_type": "technical",
            "num_questions": 2,
        })
        assert response.status_code == 200, f"Failed for role {role}: {response.text}"


@pytest.mark.asyncio
async def test_rag_generate_invalid_payload(client: AsyncClient):
    bad = {"target_role": "", "experience_level": "expert"}  # empty role + invalid level
    response = await client.post("/api/v1/rag/generate", json=bad)
    assert response.status_code == 422
