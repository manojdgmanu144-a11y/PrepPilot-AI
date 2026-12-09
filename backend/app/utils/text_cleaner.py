"""
Text cleaning utilities used by resume extraction and future RAG ingestion.
"""
import re


def clean_whitespace(text: str) -> str:
    """Collapse multiple blank lines and strip leading/trailing whitespace."""
    text = re.sub(r"\r\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def normalise_bullets(text: str) -> str:
    """Replace common bullet characters with a standard dash."""
    return re.sub(r"^[•●◦▪▸►✓✔–—]\s*", "- ", text, flags=re.MULTILINE)
