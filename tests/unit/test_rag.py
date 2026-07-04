"""Tests for the Phase 6 RAG stack (chunking, embeddings, store, pipeline, agent)."""
import numpy as np
import pytest

from agents.base.agent import AgentContext
from agents.base.bundle import CompanyDataBundle
from agents.specialists.filings import FilingsRAGAgent
from backend.app.llm.offline import OfflineLLMClient
from rag.chunking import chunk_text
from rag.embeddings import HashingEmbedder
from rag.pipeline import RAGPipeline
from rag.store import InMemoryVectorStore
from services.data import synthetic


# ── Chunking ─────────────────────────────────────────────────────────────
def test_chunk_short_text_single_chunk():
    assert chunk_text("hello world foo") == ["hello world foo"]


def test_chunk_long_text_overlaps():
    words = " ".join(str(i) for i in range(300))
    chunks = chunk_text(words, chunk_words=100, overlap=20)
    assert len(chunks) >= 3
    # Consecutive chunks share the overlap region.
    first_tail = chunks[0].split()[-20:]
    second_head = chunks[1].split()[:20]
    assert first_tail == second_head


def test_chunk_empty():
    assert chunk_text("") == []


def test_chunk_overlap_must_be_smaller():
    with pytest.raises(ValueError):
        chunk_text("a b c", chunk_words=10, overlap=10)


# ── Embeddings ───────────────────────────────────────────────────────────
def test_hashing_embedder_normalized_and_relevant():
    emb = HashingEmbedder(dim=256)
    v = emb.embed(["capital expenditure and expansion plans"])
    assert v.shape == (1, 256)
    assert np.isclose(np.linalg.norm(v[0]), 1.0, atol=1e-5)

    # A query about risk should be closer to the risk sentence than the capex one.
    docs = emb.embed(["key risk factors currency inflation competition",
                      "capital expenditure capacity expansion investment"])
    q = emb.embed(["what are the main risks"])[0]
    sims = docs @ q
    assert sims[0] > sims[1]


# ── Store + pipeline retrieval ───────────────────────────────────────────
def test_pipeline_retrieves_relevant_section():
    pipe = RAGPipeline(HashingEmbedder(dim=512), InMemoryVectorStore(),
                       chunk_words=60, overlap=15)
    n = pipe.ingest(synthetic.filings("TCS"))
    assert n > 0
    hits = pipe.query("what are the key risk factors and currency exposure", k=3)
    assert hits
    # The top hit should come from the risk_factors section.
    sources = {h.metadata["source"] for h in hits}
    assert "risk_factors" in sources


def test_pipeline_empty_query_returns_nothing():
    pipe = RAGPipeline()
    pipe.ingest(synthetic.filings("INFY"))
    assert pipe.query("") == []


# ── Filings Agent ────────────────────────────────────────────────────────
def _ctx(ticker: str) -> AgentContext:
    bundle = CompanyDataBundle(
        ticker=ticker, company_name=synthetic.known_name(ticker),
        filings=synthetic.filings(ticker),
    )
    return AgentContext(ticker=ticker, horizon_days=30, market="IN",
                        bundle=bundle, llm=OfflineLLMClient())


async def test_filings_agent_grounded_output():
    res = await FilingsRAGAgent().analyze(_ctx("TCS"))
    assert -1.0 <= res.score <= 1.0
    assert res.metrics["filings_chunks_indexed"] > 0
    assert res.signals and res.evidence
    # Evidence must be grounded in an actual filing section.
    assert all(e.source.startswith("filing:") for e in res.evidence)
    assert any("guidance" in s.label.lower() for s in res.signals)


async def test_filings_agent_no_filings():
    bundle = CompanyDataBundle(ticker="X", company_name="X Ltd", filings={})
    ctx = AgentContext(ticker="X", horizon_days=30, market="IN",
                       bundle=bundle, llm=OfflineLLMClient())
    res = await FilingsRAGAgent().analyze(ctx)
    assert res.score == 0.0
    assert res.confidence <= 0.2
