"""Text chunking for RAG ingestion.

Splits a document into overlapping word windows. Overlap preserves context across
chunk boundaries so a sentence split in two is still retrievable from either side.
"""
from __future__ import annotations

import re

_WS_RE = re.compile(r"\s+")


def normalize(text: str) -> str:
    return _WS_RE.sub(" ", (text or "").strip())


def chunk_text(
    text: str, *, chunk_words: int = 120, overlap: int = 30
) -> list[str]:
    """Split ``text`` into overlapping chunks of roughly ``chunk_words`` words."""
    if overlap >= chunk_words:
        raise ValueError("overlap must be smaller than chunk_words")
    words = normalize(text).split(" ")
    if not words or words == [""]:
        return []
    if len(words) <= chunk_words:
        return [" ".join(words)]

    step = chunk_words - overlap
    chunks: list[str] = []
    for start in range(0, len(words), step):
        window = words[start : start + chunk_words]
        if not window:
            break
        chunks.append(" ".join(window))
        if start + chunk_words >= len(words):
            break
    return chunks
