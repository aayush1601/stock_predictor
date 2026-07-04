"""RAGPipeline — ingest documents, retrieve relevant passages.

Ties together the chunker, embedder and vector store behind a tiny API:
``ingest(documents)`` then ``query(question, k)``. The default configuration is fully
offline (hashing embedder + in-memory store); ``build_default_pipeline`` upgrades to
sentence-transformers + ChromaDB when those are installed and enabled in settings.
"""
from __future__ import annotations

import numpy as np

from rag.chunking import chunk_text
from rag.embeddings import Embedder, HashingEmbedder
from rag.loader import load_documents
from rag.store import InMemoryVectorStore, RetrievedChunk, VectorStore


class RAGPipeline:
    def __init__(
        self,
        embedder: Embedder | None = None,
        store: VectorStore | None = None,
        *,
        chunk_words: int = 120,
        overlap: int = 30,
    ) -> None:
        self._embedder = embedder or HashingEmbedder()
        self._store = store or InMemoryVectorStore()
        self._chunk_words = chunk_words
        self._overlap = overlap

    def ingest(self, documents: dict[str, str]) -> int:
        """Chunk + embed + store a ``{title: text-or-pdf-path}`` mapping.

        Returns the number of chunks indexed.
        """
        docs = load_documents(documents)
        texts: list[str] = []
        metas: list[dict] = []
        for title, text in docs:
            for i, chunk in enumerate(
                chunk_text(text, chunk_words=self._chunk_words, overlap=self._overlap)
            ):
                texts.append(chunk)
                metas.append({"source": title, "chunk": i})
        if not texts:
            return 0
        vectors = self._embedder.embed(texts)
        self._store.add(vectors, texts, metas)
        return len(texts)

    def query(self, question: str, k: int = 4) -> list[RetrievedChunk]:
        """Return the top-k chunks most relevant to ``question``."""
        if len(self._store) == 0 or not question.strip():
            return []
        qvec = self._embedder.embed([question])[0].astype(np.float32)
        return self._store.query(qvec, k=k)

    def __len__(self) -> int:
        return len(self._store)


def build_default_pipeline(
    *, use_semantic: bool = False, chroma_dir: str | None = None,
    embedding_model: str = "", collection: str = "filings",
) -> RAGPipeline:
    """Construct a pipeline, upgrading to semantic/persistent backends if available."""
    embedder: Embedder = HashingEmbedder()
    if use_semantic:
        from rag.embeddings import default_embedder
        embedder = default_embedder(embedding_model, use_semantic=True)

    store: VectorStore = InMemoryVectorStore()
    if chroma_dir:
        try:
            from rag.store import ChromaVectorStore
            store = ChromaVectorStore(collection, chroma_dir)
        except Exception:
            store = InMemoryVectorStore()  # fall back if chromadb missing
    return RAGPipeline(embedder, store)


__all__ = ["RAGPipeline", "build_default_pipeline"]
