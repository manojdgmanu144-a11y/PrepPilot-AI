"""
Document chunker — splits markdown/text documents into overlapping chunks with metadata.

Design:
- Splits on paragraph/section boundaries first, then by character limit.
- Each chunk carries metadata: source, topic, category, job_role, chunk_index, total_chunks.
- No external dependencies — pure Python.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class DocumentChunk:
    """A single text chunk with associated metadata."""
    text: str
    source: str          # filename without extension
    title: str           # document title (first heading or filename)
    topic: str           # e.g. "Data Structures", "Behavioural"
    category: str        # "technical" | "behavioural" | "hr" | "project" | "general"
    job_role: str        # "all" or specific role slug
    chunk_index: int
    total_chunks: int    # filled in after all chunks are generated
    chunk_id: str = ""   # e.g. "dsa_0", "dsa_1" — filled after total_chunks known

    def to_metadata(self) -> dict:
        return {
            "source":       self.source,
            "title":        self.title,
            "topic":        self.topic,
            "category":     self.category,
            "job_role":     self.job_role,
            "chunk_index":  self.chunk_index,
            "total_chunks": self.total_chunks,
            "chunk_id":     self.chunk_id,
        }


# ── Document registry ─────────────────────────────────────────────────────────
# Maps filename stem → (topic, category, job_role)

DOCUMENT_METADATA: dict[str, tuple[str, str, str]] = {
    "dsa":               ("Data Structures and Algorithms", "technical", "all"),
    "dbms":              ("Database Management Systems",    "technical", "all"),
    "os_concepts":       ("Operating Systems",             "technical", "all"),
    "networking":        ("Computer Networks",             "technical", "all"),
    "system_design":     ("System Design and Software Engineering", "technical", "all"),
    "ai_ml":             ("AI and Machine Learning",       "technical", "ai_ml_engineer"),
    "behavioral":        ("Behavioural Interview Preparation", "behavioural", "all"),
    "hr_guide":          ("HR Interview Guide",            "hr",         "all"),
    "python_developer":  ("Python Developer Preparation",  "technical", "python_developer"),
    "software_developer":("Software and Java Developer Preparation", "technical", "software_developer"),
    "data_analyst":      ("Data Analyst Preparation",      "technical", "data_analyst"),
}


def _extract_title(text: str, filename: str) -> str:
    """Return the first H1/H2 heading or the filename as title."""
    for line in text.splitlines()[:5]:
        line = line.strip()
        if line.startswith("# "):
            return line[2:].split("—")[0].strip()
        if line.startswith("## "):
            return line[3:].split("—")[0].strip()
    return filename.replace("_", " ").title()


def _split_into_paragraphs(text: str) -> list[str]:
    """Split on double newlines (paragraph breaks), skipping comment lines."""
    paragraphs = []
    for block in re.split(r"\n{2,}", text):
        block = block.strip()
        # Skip pure comment lines (start with #) and empty blocks
        if not block or all(line.startswith("#") for line in block.splitlines() if line.strip()):
            continue
        paragraphs.append(block)
    return paragraphs


def chunk_text(
    text: str,
    source: str,
    *,
    chunk_size: int = 600,
    overlap: int = 100,
) -> list[DocumentChunk]:
    """
    Split text into overlapping chunks.

    Strategy:
    1. Split on double newlines (paragraph boundaries).
    2. Merge small paragraphs until chunk_size is reached.
    3. When a paragraph alone exceeds chunk_size, split it by sentences.
    4. Add overlap from the end of the previous chunk to the start of the next.
    """
    meta = DOCUMENT_METADATA.get(source, ("General Interview Preparation", "general", "all"))
    topic, category, job_role = meta

    paragraphs = _split_into_paragraphs(text)
    if not paragraphs:
        return []

    # Merge paragraphs into chunks
    raw_chunks: list[str] = []
    current = ""

    for para in paragraphs:
        if len(current) + len(para) + 2 <= chunk_size:
            current = (current + "\n\n" + para).strip() if current else para
        else:
            if current:
                raw_chunks.append(current)
            # If single paragraph exceeds chunk_size, split by sentence
            if len(para) > chunk_size:
                sentences = re.split(r"(?<=[.!?])\s+", para)
                bucket = ""
                for sent in sentences:
                    if len(bucket) + len(sent) + 1 <= chunk_size:
                        bucket = (bucket + " " + sent).strip() if bucket else sent
                    else:
                        if bucket:
                            raw_chunks.append(bucket)
                        bucket = sent
                if bucket:
                    raw_chunks.append(bucket)
                current = ""
            else:
                current = para

    if current:
        raw_chunks.append(current)

    if not raw_chunks:
        return []

    # Apply overlap
    overlapped: list[str] = []
    for i, chunk in enumerate(raw_chunks):
        if i > 0 and overlap > 0:
            tail = raw_chunks[i - 1][-overlap:]
            # Only add overlap if it ends cleanly on whitespace
            tail = tail[tail.find(" ") + 1:] if " " in tail else tail
            chunk = tail.strip() + " " + chunk if tail.strip() else chunk
        overlapped.append(chunk)

    # Build DocumentChunk objects
    # We read the title from the original text
    title_text = text[:500]
    title = _extract_title(title_text, source)

    chunks: list[DocumentChunk] = []
    for i, text_chunk in enumerate(overlapped):
        dc = DocumentChunk(
            text=text_chunk,
            source=source,
            title=title,
            topic=topic,
            category=category,
            job_role=job_role,
            chunk_index=i,
            total_chunks=0,  # filled below
        )
        chunks.append(dc)

    total = len(chunks)
    for dc in chunks:
        dc.total_chunks = total
        dc.chunk_id = f"{source}_{dc.chunk_index}"

    return chunks


def chunk_file(path: Path, **kwargs) -> list[DocumentChunk]:
    """Read a markdown/text file and chunk it."""
    text = path.read_text(encoding="utf-8")
    return chunk_text(text, source=path.stem, **kwargs)
