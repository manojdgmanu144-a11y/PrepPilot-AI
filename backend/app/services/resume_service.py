"""
Resume processing service.

Extracts structured information from raw PDF bytes using PyMuPDF (fitz).
No AI is used in this phase — all extraction is rule-based regex/keyword matching.
Phase 3 will add an LLM pass on top of this structured output.

Design decisions:
- Never store or log raw resume text.
- Only return structured fields (skills, education, projects, etc.).
- If a field cannot be found, return None / empty list — never invent information.
- Warn (via extraction_warnings) for edge cases: scanned PDFs, empty pages, etc.
"""
from __future__ import annotations
import re
import json
import logging

try:
    import fitz  # PyMuPDF
    _FITZ_AVAILABLE = True
except ImportError:
    _FITZ_AVAILABLE = False

from app.schemas.resume import ExtractedResume
from app.schemas.profile import ProjectItem
from app.utils.text_cleaner import clean_whitespace, normalise_bullets

logger = logging.getLogger(__name__)

# ── Keyword dictionaries ─────────────────────────────────────────────────────

PROGRAMMING_LANGUAGES = [
    "python", "java", "javascript", "typescript", "c++", "c#", "c", "go", "rust",
    "kotlin", "swift", "scala", "ruby", "php", "r", "matlab", "bash", "shell",
    "sql", "pl/sql", "dart", "elixir", "haskell", "perl", "lua",
]

TECHNICAL_SKILLS = [
    # Frameworks / libraries
    "react", "angular", "vue", "next.js", "fastapi", "django", "flask", "spring boot",
    "node.js", "express", "tensorflow", "pytorch", "scikit-learn", "keras", "pandas",
    "numpy", "matplotlib", "seaborn", "hugging face", "langchain", "openai",
    # Cloud / DevOps
    "aws", "azure", "gcp", "google cloud", "docker", "kubernetes", "terraform",
    "ansible", "jenkins", "github actions", "ci/cd",
    # Databases
    "mysql", "postgresql", "sqlite", "mongodb", "redis", "elasticsearch",
    "cassandra", "dynamodb", "firebase",
    # AI / ML
    "machine learning", "deep learning", "nlp", "computer vision", "rag",
    "llm", "generative ai", "data science", "data analysis",
    # Other tech
    "git", "linux", "rest api", "graphql", "microservices", "agile", "scrum",
]

DEGREE_PATTERNS = [
    r"\b(b\.?tech|bachelor\s+of\s+technology)\b",
    r"\b(b\.?e\.?|bachelor\s+of\s+engineering)\b",
    r"\b(b\.?sc\.?|bachelor\s+of\s+science)\b",
    r"\b(b\.?c\.?a\.?|bachelor\s+of\s+computer\s+application)\b",
    r"\b(m\.?tech|master\s+of\s+technology)\b",
    r"\b(m\.?e\.?|master\s+of\s+engineering)\b",
    r"\b(m\.?sc\.?|master\s+of\s+science)\b",
    r"\b(m\.?c\.?a\.?|master\s+of\s+computer\s+application)\b",
    r"\b(mba|master\s+of\s+business\s+administration)\b",
    r"\b(ph\.?d\.?|doctorate)\b",
    r"\b(diploma)\b",
]

EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")

SECTION_HEADERS = {
    "skills":      re.compile(r"^\s*(technical\s+skills?|skills?|core\s+competencies|expertise)\s*:?\s*$", re.I),
    "education":   re.compile(r"^\s*(education|academic\s+background|qualifications?)\s*:?\s*$", re.I),
    "projects":    re.compile(r"^\s*(projects?|personal\s+projects?|academic\s+projects?|key\s+projects?)\s*:?\s*$", re.I),
    "experience":  re.compile(r"^\s*(experience|work\s+experience|professional\s+experience|employment)\s*:?\s*$", re.I),
    "summary":     re.compile(r"^\s*(summary|profile|objective|about\s+me|overview)\s*:?\s*$", re.I),
}


# ── Public entry point ───────────────────────────────────────────────────────

def extract_from_bytes(pdf_bytes: bytes) -> ExtractedResume:
    """
    Main extraction function. Accepts raw PDF bytes, returns ExtractedResume.
    Safe to call on any PDF — all failures are caught and reported as warnings.
    """
    if not _FITZ_AVAILABLE:
        return ExtractedResume(
            raw_text_length=0,
            extraction_warnings=["PyMuPDF (fitz) is not installed. Resume extraction unavailable."],
        )

    warnings: list[str] = []
    full_text = ""

    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        logger.warning("Could not open PDF: %s", exc)
        return ExtractedResume(
            raw_text_length=0,
            extraction_warnings=[f"Could not parse PDF: {exc}"],
        )

    page_texts: list[str] = []
    for page_num, page in enumerate(doc, start=1):
        try:
            text = page.get_text("text")
            if not text.strip():
                warnings.append(f"Page {page_num} has no extractable text (may be an image/scanned page).")
            page_texts.append(text)
        except Exception as exc:
            warnings.append(f"Could not extract text from page {page_num}: {exc}")

    doc.close()

    if not page_texts:
        return ExtractedResume(
            raw_text_length=0,
            extraction_warnings=["No text could be extracted from any page of the PDF."],
        )

    full_text = clean_whitespace("\n".join(page_texts))
    full_text = normalise_bullets(full_text)

    if len(full_text) < 50:
        warnings.append("Very little text was extracted. The PDF may be image-based (scanned).")

    # ── Run all extractors ───────────────────────────────────────────────────
    email       = _extract_email(full_text)
    name        = _extract_name(full_text, email)
    education   = _extract_education(full_text)
    university  = _extract_university(full_text)
    skills      = _extract_skills(full_text)
    prog_langs  = _extract_programming_languages(full_text)
    projects    = _extract_projects(full_text)
    summary     = _extract_summary(full_text)

    return ExtractedResume(
        raw_text_length=len(full_text),
        name=name,
        email=email,
        education=education,
        university=university,
        skills=skills,
        programming_languages=prog_langs,
        projects=projects,
        summary=summary,
        extraction_warnings=warnings,
    )


# ── Individual extractors ────────────────────────────────────────────────────

def _extract_email(text: str) -> str | None:
    match = EMAIL_PATTERN.search(text)
    return match.group(0).lower() if match else None


def _extract_name(text: str, email: str | None) -> str | None:
    """
    Heuristic: the candidate's name is usually the first non-empty line
    that is not a contact detail and looks like 2–4 capitalised words.
    """
    name_re = re.compile(r"^([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})$")
    for line in text.splitlines()[:15]:
        line = line.strip()
        if not line:
            continue
        # Skip lines that look like contact info or section headers
        if EMAIL_PATTERN.search(line):
            continue
        if re.search(r"[\d@+|/\\]", line):
            continue
        if len(line) > 50:
            continue
        if name_re.match(line):
            return line
    return None


def _extract_education(text: str) -> str | None:
    """Return the first degree pattern found in the document."""
    text_lower = text.lower()
    for pattern in DEGREE_PATTERNS:
        m = re.search(pattern, text_lower)
        if m:
            # Capitalise the matched span
            start, end = m.span()
            return text[start:end].strip()
    return None


def _extract_university(text: str) -> str | None:
    """
    Look for lines containing university-indicator words near an education section.
    """
    univ_re = re.compile(
        r"(university|institute\s+of\s+technology|college\s+of\s+engineering|"
        r"iit\s+|nit\s+|bits\s+|vit\s+|srm\s+|amity|manipal|"
        r"institute|college|school\s+of)",
        re.I,
    )
    for line in text.splitlines():
        line = line.strip()
        if univ_re.search(line) and 5 < len(line) < 120:
            return line
    return None


def _extract_skills(text: str) -> list[str]:
    text_lower = text.lower()
    found = []
    for skill in TECHNICAL_SKILLS:
        if re.search(r"\b" + re.escape(skill) + r"\b", text_lower):
            found.append(skill.title() if " " not in skill else skill)
    return sorted(set(found))


def _extract_programming_languages(text: str) -> list[str]:
    text_lower = text.lower()
    found = []
    for lang in PROGRAMMING_LANGUAGES:
        if re.search(r"\b" + re.escape(lang) + r"\b", text_lower):
            found.append(lang.upper() if len(lang) <= 3 else lang.capitalize())
    return sorted(set(found))


def _extract_projects(text: str) -> list[ProjectItem]:
    """
    Find the Projects section and parse individual project entries.
    Returns up to 6 projects.
    """
    sections = _split_sections(text)
    project_text = sections.get("projects", "")
    if not project_text.strip():
        return []

    projects: list[ProjectItem] = []
    # Split on lines that look like project titles (short, title-cased, possibly bold/ALLCAPS)
    # or on numbered entries: "1.", "•", "-"
    blocks = re.split(r"\n(?=[A-Z0-9•\-])", project_text)
    for block in blocks[:6]:
        block = block.strip()
        if not block or len(block) < 10:
            continue
        lines = [l.strip() for l in block.splitlines() if l.strip()]
        if not lines:
            continue
        title = lines[0].lstrip("0123456789.-•● ").strip()
        description = " ".join(lines[1:3]) if len(lines) > 1 else ""
        # Extract tech used in this block
        block_lower = block.lower()
        tech = [
            t.upper() if len(t) <= 3 else t.capitalize()
            for t in PROGRAMMING_LANGUAGES
            if re.search(r"\b" + re.escape(t) + r"\b", block_lower)
        ] + [
            s.title() if " " not in s else s
            for s in TECHNICAL_SKILLS
            if re.search(r"\b" + re.escape(s) + r"\b", block_lower)
        ]
        projects.append(ProjectItem(name=title[:100], description=description[:300], tech=sorted(set(tech[:8]))))

    return projects


def _extract_summary(text: str) -> str | None:
    sections = _split_sections(text)
    summary = sections.get("summary", "").strip()
    if summary and len(summary) > 20:
        # Return first 500 chars — just enough for a profile summary
        return summary[:500]
    return None


def _split_sections(text: str) -> dict[str, str]:
    """
    Split document text into named sections using SECTION_HEADERS patterns.
    Returns a dict of section_name → section_text.
    """
    lines = text.splitlines()
    sections: dict[str, str] = {}
    current_section: str | None = None
    buffer: list[str] = []

    for line in lines:
        matched_section = None
        for name, pattern in SECTION_HEADERS.items():
            if pattern.match(line):
                matched_section = name
                break

        if matched_section:
            if current_section and buffer:
                sections[current_section] = "\n".join(buffer).strip()
            current_section = matched_section
            buffer = []
        elif current_section:
            buffer.append(line)

    if current_section and buffer:
        sections[current_section] = "\n".join(buffer).strip()

    return sections
