"""Document loading for RAG.

Extracts text from filing PDFs when ``pypdf`` is available, and accepts plain-text /
in-memory documents otherwise. A "document" is any source that yields text to chunk.
"""
from __future__ import annotations

from pathlib import Path

from backend.app.core.logging import get_logger

logger = get_logger("rag.loader")


def load_pdf(path: str | Path) -> str:
    """Extract concatenated text from a PDF. Returns '' if pypdf is missing or fails."""
    try:
        from pypdf import PdfReader  # lazy
    except ImportError:
        logger.info("pypdf_unavailable")
        return ""
    try:
        reader = PdfReader(str(path))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    except Exception as exc:
        logger.warning("pdf_load_failed", path=str(path), error=str(exc)[:160])
        return ""


def load_documents(sources: dict[str, str]) -> list[tuple[str, str]]:
    """Normalize a ``{title: text-or-path}`` mapping into ``[(title, text), ...]``.

    A value ending in ``.pdf`` that exists on disk is loaded as a PDF; otherwise the
    value is treated as raw text (this is how synthetic filings are ingested).
    """
    docs: list[tuple[str, str]] = []
    for title, value in sources.items():
        if isinstance(value, str) and value.lower().endswith(".pdf") and Path(value).exists():
            text = load_pdf(value)
        else:
            text = value or ""
        if text.strip():
            docs.append((title, text))
    return docs
