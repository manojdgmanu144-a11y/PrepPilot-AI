"""
Pydantic schemas for Knowledge Base and RAG endpoints.
"""
from __future__ import annotations
from pydantic import BaseModel, Field


# ── Knowledge base ────────────────────────────────────────────────────────────

class IngestRequest(BaseModel):
    force_reingest: bool = Field(
        False, description="If true, delete and re-embed all existing documents."
    )


class IngestDetail(BaseModel):
    file: str
    source: str = ""
    topic: str = ""
    chunks_added: int
    chunks_skipped: int


class IngestResponse(BaseModel):
    files_processed: int
    total_chunks_added: int
    total_chunks_skipped: int
    details: list[IngestDetail]
    errors: list[str]
    message: str


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=500)
    job_role: str = Field("software_developer", max_length=60)
    question_type: str = Field("technical", pattern="^(technical|behavioural|hr|project)$")
    n_results: int = Field(5, ge=1, le=20)


class SourceCitation(BaseModel):
    title: str
    topic: str
    source: str
    relevance_score: float


class KnowledgeSearchResult(BaseModel):
    text: str
    metadata: dict
    relevance_score: float


class KnowledgeSearchResponse(BaseModel):
    query: str
    results: list[KnowledgeSearchResult]
    sources: list[SourceCitation]
    total_results: int
    retrieval_grounded: bool
    embedding_provider: str


class KnowledgeStatsResponse(BaseModel):
    total_chunks: int
    collection_name: str
    chunks_by_source: dict[str, int]
    knowledge_base_ready: bool


# ── RAG generation ────────────────────────────────────────────────────────────

class RAGGenerateRequest(BaseModel):
    target_role: str = Field(..., min_length=1, max_length=60)
    experience_level: str = Field("beginner", pattern="^(beginner|intermediate|advanced)$")
    question_type: str = Field("technical", pattern="^(technical|behavioural|hr|project)$")
    skills: list[str] = Field(default_factory=list)
    num_questions: int = Field(5, ge=1, le=10)
    topic_hint: str | None = Field(None, max_length=120)
    use_rag: bool = Field(True, description="Whether to use RAG context (always True in production)")


class RAGSourceItem(BaseModel):
    title: str
    topic: str
    source: str
    relevance_score: float


class RAGGenerateResponse(BaseModel):
    model_config = {"protected_namespaces": ()}
    questions: list
    mock_mode: bool
    model_id: str | None
    retrieval_grounded: bool
    sources: list[RAGSourceItem]
    mock_warning: str | None = None
    rag_note: str | None = None
