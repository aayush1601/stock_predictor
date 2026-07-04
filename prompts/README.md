# Prompts

Versioned LLM prompt templates used by the LLM-backed agents (News, Filings/RAG) when
a hosted provider is configured (`LLM_PROVIDER != offline`). Keep prompts here — not
inline in code — so they can be reviewed, diffed and A/B tested.

Convention: one file per task, suffixed with a version, e.g.
`news_summary.v1.md`, `filings_qa.v1.md`. Load via a small template helper (Phase 8).
