"""Embedding backends for RAG.

Default is a **dependency-free** hashing embedder (bag-of-words hashed into a fixed
dimension, L2-normalized) so retrieval works with zero installs and is deterministic
— ideal for the offline core and tests. When ``sentence-transformers`` is installed,
:class:`SentenceTransformerEmbedder` gives semantically richer vectors; both satisfy
the same :class:`Embedder` protocol so the pipeline is agnostic.
"""
from __future__ import annotations

import re
from functools import lru_cache
from typing import Protocol, runtime_checkable

import numpy as np

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_STOP = frozenset(
    "the a an and or of to in for on with is are was were be by as at from this that "
    "it its our we their they will has have had not but".split()
)


def _stem(token: str) -> str:
    """Very light stemming so 'risk'/'risks', 'plan'/'plans' match lexically."""
    if len(token) > 4 and token.endswith("ies"):
        return token[:-3] + "y"
    if len(token) > 3 and token.endswith("s") and not token.endswith("ss"):
        return token[:-1]
    return token


def _tokens(text: str) -> list[str]:
    return [
        _stem(t) for t in _TOKEN_RE.findall((text or "").lower()) if t not in _STOP
    ]


@runtime_checkable
class Embedder(Protocol):
    dim: int

    def embed(self, texts: list[str]) -> np.ndarray:
        """Return an (n, dim) L2-normalized float32 matrix."""


class HashingEmbedder:
    """Deterministic hashing bag-of-words embedder (no external deps)."""

    def __init__(self, dim: int = 512) -> None:
        self.dim = dim

    def _vector(self, text: str) -> np.ndarray:
        vec = np.zeros(self.dim, dtype=np.float32)
        for tok in _tokens(text):
            # Signed hashing trick reduces collisions cancelling in one direction.
            h = hash(tok)
            idx = h % self.dim
            sign = 1.0 if (h >> 31) & 1 else -1.0
            vec[idx] += sign
        norm = np.linalg.norm(vec)
        return vec / norm if norm > 0 else vec

    def embed(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        return np.vstack([self._vector(t) for t in texts])


class SentenceTransformerEmbedder:
    """Wraps a sentence-transformers model (semantic embeddings)."""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        from sentence_transformers import SentenceTransformer  # lazy

        self._model = SentenceTransformer(model_name)
        self.dim = self._model.get_sentence_embedding_dimension()

    def embed(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        vecs = self._model.encode(texts, normalize_embeddings=True)
        return np.asarray(vecs, dtype=np.float32)


@lru_cache(maxsize=1)
def default_embedder(model_name: str = "", *, use_semantic: bool = False) -> Embedder:
    """Return a semantic embedder if requested and available, else the hashing one."""
    if use_semantic:
        try:
            return SentenceTransformerEmbedder(model_name) if model_name else \
                SentenceTransformerEmbedder()
        except Exception:
            pass  # fall back silently to hashing
    return HashingEmbedder()
