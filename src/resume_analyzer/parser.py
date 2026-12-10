"""Read resume text from .txt, .md, .pdf and .docx files."""

from __future__ import annotations

import tempfile
from pathlib import Path

TEXT_SUFFIXES = {".txt", ".md", ".text"}


class ResumeParseError(Exception):
    """Raised when a resume file cannot be read."""


def extract_text(path: str | Path) -> str:
    """Extract plain text from a resume file.

    PDF and DOCX support needs the optional extras:
    ``pip install resume-analyzer[all]``.
    """
    file = Path(path)
    if not file.is_file():
        raise ResumeParseError(f"File not found: {file}")

    suffix = file.suffix.lower()
    if suffix in TEXT_SUFFIXES:
        return file.read_text(encoding="utf-8", errors="replace")
    if suffix == ".pdf":
        return _read_pdf(file)
    if suffix == ".docx":
        return _read_docx(file)
    raise ResumeParseError(
        f"Unsupported file type '{suffix}'. Use .pdf, .docx, .txt or .md."
    )


def extract_text_from_bytes(data: bytes, filename: str) -> str:
    """Extract text from uploaded file content (used by the web app)."""
    suffix = Path(filename).suffix.lower()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / f"resume{suffix}"
        path.write_bytes(data)
        return extract_text(path)


def _read_pdf(file: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise ResumeParseError("PDF support requires: pip install pypdf") from exc
    try:
        reader = PdfReader(str(file))
        text = "\n".join((page.extract_text() or "") for page in reader.pages)
    except Exception as exc:  # pypdf raises many error types for bad files
        raise ResumeParseError(f"Could not read PDF: {exc}") from exc
    if not text.strip():
        raise ResumeParseError(
            "No text found in PDF. It may be a scanned image; ATS systems cannot read those either."
        )
    return text


def _read_docx(file: Path) -> str:
    try:
        import docx
    except ImportError as exc:
        raise ResumeParseError("DOCX support requires: pip install python-docx") from exc
    try:
        document = docx.Document(str(file))
    except Exception as exc:
        raise ResumeParseError(f"Could not read DOCX: {exc}") from exc
    return "\n".join(p.text for p in document.paragraphs)
