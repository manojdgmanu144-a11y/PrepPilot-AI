"""
PDF file validation helpers.
Checks MIME type (magic bytes), file size and basic readability.
"""
from __future__ import annotations
from fastapi import UploadFile, HTTPException
from app.config import get_settings

# PDF magic bytes: %PDF
_PDF_MAGIC = b"%PDF"

settings = get_settings()


async def validate_pdf(file: UploadFile) -> bytes:
    """
    Read the uploaded file into memory, validate it and return the raw bytes.
    Raises HTTPException(400) for invalid files.
    Raises HTTPException(413) for files that exceed the size limit.
    """
    # 1. Check declared content-type (soft check — not trusted alone)
    ct = (file.content_type or "").lower()
    if ct and ct not in ("application/pdf", "application/octet-stream"):
        raise HTTPException(
            status_code=400,
            detail=f"Only PDF files are accepted. Received content-type: {ct}",
        )

    # 2. Read the file
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # 3. Size limit
    if len(raw) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=(
                f"File exceeds the {settings.max_upload_mb} MB limit "
                f"({len(raw) / 1_048_576:.1f} MB uploaded)."
            ),
        )

    # 4. Magic bytes
    if not raw.startswith(_PDF_MAGIC):
        raise HTTPException(
            status_code=400,
            detail="File does not appear to be a valid PDF (magic bytes check failed).",
        )

    return raw
