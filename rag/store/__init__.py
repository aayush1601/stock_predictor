"""Vector store backends for RAG.

Default :class:`InMemoryVectorStore` (numpy cosine) needs no external services and
is used for the offline core and tests. :class:`ChromaVectorStore` persists to
ChromaDB when installed. Both implement the same :class:`VectorStore` protocol; the
pipeline chooses one via config.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

import numpy as np


@dataclass(slots=True)
class RetrievedChunk:
    text: str
    score: float
    metadata: dict = field(default_factory=dict)


@runtime_checkable
class VectorStore(Protocol):
    def add(self, vectors: np.ndarray, texts: list[str], metadatas: list[dict]) -> None: ...
    def query(self, vector: np.ndarray, k: int = 4) -> list[RetrievedChunk]: ...
    def __len__(self) -> int: ...


class InMemoryVectorStore:
    """Cosine-similarity store over L2-normalized vectors held in memory."""

    def __init__(self) -> None:
        self._vectors: np.ndarray | None = None
        self._texts: list[str] = []
        self._metas: list[dict] = []

    def add(self, vectors: np.ndarray, texts: list[str], metadatas: list[dict]) -> None:
        if len(texts) == 0:
            return
        self._vectors = vectors if self._vectors is None else np.vstack([self._vectors, vectors])
        self._texts.extend(texts)
        self._metas.extend(metadatas)

    def query(self, vector: np.ndarray, k: int = 4) -> list[RetrievedChunk]:
        if self._vectors is None or len(self._texts) == 0:
            return []
        # Vectors are L2-normalized, so dot product == cosine similarity.
        sims = self._vectors @ vector.reshape(-1)
        k = min(k, len(self._texts))
        top = np.argsort(-sims)[:k]
        return [
            RetrievedChunk(text=self._texts[i], score=float(sims[i]), metadata=self._metas[i])
            for i in top
        ]

    def __len__(self) -> int:
        return len(self._texts)


class ChromaVectorStore:
    """Persistent store backed by ChromaDB (used when installed)."""

    def __init__(self, collection: str, persist_dir: str) -> None:
        import chromadb  # lazy

        self._client = chromadb.PersistentClient(path=persist_dir)
        self._col = self._client.get_or_create_collection(
            collection, metadata={"hnsw:space": "cosine"}
        )
        self._n = self._col.count()

    def add(self, vectors: np.ndarray, texts: list[str], metadatas: list[dict]) -> None:
        if len(texts) == 0:
            return
        ids = [f"c{self._n + i}" for i in range(len(texts))]
        self._col.add(
            ids=ids,
            embeddings=[v.tolist() for v in vectors],
            documents=texts,
            metadatas=metadatas,
        )
        self._n += len(texts)

    def query(self, vector: np.ndarray, k: int = 4) -> list[RetrievedChunk]:
        res = self._col.query(query_embeddings=[vector.tolist()], n_results=k)
        docs = (res.get("documents") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]
        dists = (res.get("distances") or [[]])[0]
        return [
            RetrievedChunk(text=d, score=1.0 - float(dist), metadata=m or {})
            for d, m, dist in zip(docs, metas, dists, strict=False)
        ]

    def __len__(self) -> int:
        return self._n


__all__ = [
    "RetrievedChunk",
    "VectorStore",
    "InMemoryVectorStore",
    "ChromaVectorStore",
]
