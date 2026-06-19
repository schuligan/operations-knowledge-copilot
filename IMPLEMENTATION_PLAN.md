# Implementation Plan — Operations Knowledge Copilot

This document is the engineering plan behind the repo: goals, architecture, data
flow, component responsibilities, key trade-offs, and the phased build order.

## 1. Goals

**Primary goal.** A retrieval-augmented "team knowledge copilot" that lets an
operations engineer ask plain-English questions over a corpus of runbooks/FAQs
and get answers that are *grounded and cited* — every fact traceable to a source
document and chunk.

**Secondary goals.**

1. **Trustworthy write-back.** The copilot can grow the knowledge base, but never
   silently. Proposed notes are previewed as a diff and committed only on explicit
   human approval, with an audit trail.
2. **Runs anywhere, no secrets.** The full pipeline must execute offline in CI
   with zero configuration (MOCK mode), and upgrade to a real LLM when a key is
   present — without code changes.
3. **Extensible ingestion.** Knowledge isn't only in markdown; a connector seam
   lets other sources (Slack, Gmail) feed the same pipeline.

**Non-goals.** Production-scale embeddings, multi-tenant auth, live API sync, and
a web UI are explicitly out of scope (see Roadmap). This is a patterns demo.

## 2. Architecture

A linear RAG pipeline with two side-flows (write-back and connectors):

```
load → chunk → embed → index            (ingest)
question → embed → retrieve → answer    (ask)
propose → diff → approve → write → audit (write-back)
```

Each stage is a small module with a single responsibility, wired together in
`pipeline.py`. The CLI (`cli.py`) is a thin presentation layer over the pipeline.

### Key abstractions

- **`Embedder` protocol** — decouples indexing/retrieval from any specific
  embedding model. The offline `HashingEmbedder` satisfies it; a hosted provider
  could too.
- **Vector store wrapper** — `open_store()` returns a Chroma-backed store when
  available, else an in-memory cosine store. Both speak in `Chunk` /
  `RetrievedChunk` models, so callers never touch a backend API.
- **Answerer** — `build_answer()` switches between the MOCK assembler and the
  Claude path based on `Config.mock_mode`, returning the same `Answer` model
  either way.

## 3. Data flow

1. **Ingest.** `load_documents` reads top-level markdown from the KB dir.
   `chunk_documents` packs paragraphs greedily into ≤700-char `Chunk`s with stable
   `doc#index` ids. The embedder vectorizes each chunk; the store indexes them.
   With `--with-connectors`, Slack/Gmail stubs add normalized `ConnectorDocument`s
   to the same chunking step.
2. **Ask.** The question is embedded and matched against the index (top-k cosine).
   Retrieved chunks become both the LLM context and the `Citation` list. The
   answerer produces an `Answer` carrying text + citations + a `mock_mode` flag.
3. **Write-back.** `propose_note` builds a `WriteProposal` (no disk write) and a
   unified diff. `commit_proposal` writes **only** when `approved=True` and records
   a `committed`/`rejected` event to the JSONL audit log.

## 4. Component responsibilities

| Module | Responsibility |
|---|---|
| `config.py` | Resolve env → immutable `Config`; detect MOCK mode. |
| `models.py` | Pydantic models: `Chunk`, `RetrievedChunk`, `Citation`, `Answer`. |
| `chunking.py` | Load docs; paragraph-pack into chunks. |
| `embedding.py` | `Embedder` protocol + deterministic `HashingEmbedder`. |
| `vector_store.py` | Chroma store + in-memory fallback behind one interface. |
| `retrieval.py` | Question → ranked `RetrievedChunk`s. |
| `answer.py` | MOCK assembler + Claude path → `Answer` with citations. |
| `audit.py` | Append-only JSONL audit log read/write. |
| `writeback.py` | Proposal, diff, path-safety, approval-gated commit. |
| `connectors/` | Base interface + Slack/Gmail demo stubs. |
| `pipeline.py` | Compose stages into `ingest` / `ask`. |
| `cli.py` | Argparse subcommands + rich rendering. |

## 5. Key decisions & trade-offs

- **Hashing embedder as the default, not a downloaded model.** A feature-hashing
  embedder is deterministic, dependency-free, and offline — so CI and a fresh
  clone work with zero secrets and zero model download. The trade-off is lower
  semantic quality than a learned model; acceptable for a synthetic demo corpus,
  and the `Embedder` seam makes upgrading a one-file change.
- **Anthropic has no first-party embeddings endpoint.** Rather than couple
  embeddings to a second vendor, the real-vs-mock split lives only in the
  *answer* path; embeddings stay local. This keeps the "runs offline" guarantee
  total and avoids a hidden network dependency in retrieval.
- **Chroma with an in-memory fallback** rather than requiring Chroma. The demo
  must run even if the optional native dependency fails to build, so the wrapper
  degrades silently and tests pin the in-memory path.
- **Write-back is opt-in and audited, never automatic.** LLMs hallucinate; an
  unattended write loop would corrupt the KB. The diff + approval gate + audit log
  is the smallest honest version of human-in-the-loop governance.
- **Per-call in-memory ingest in `ask` (CLI).** For a tiny synthetic corpus,
  re-ingesting in-process keeps the CLI robust regardless of persistence state.
  At real scale you'd rely on the persisted Chroma store from `ingest`; the
  `ask()` (persistent) and `ask_in_memory()` paths both exist for that reason.
- **Graceful degradation over hard failure.** A failed live LLM call falls back to
  the MOCK answer with a visible note rather than crashing the CLI.

## 6. Phased build plan

- **Phase 0 — Skeleton.** Package layout, config, models, `.gitignore`,
  `.env.example`, license. *(done)*
- **Phase 1 — Ingestion core.** Loader + chunker + deterministic embedder +
  vector store wrapper. *(done)*
- **Phase 2 — Retrieval + answers.** Top-k retrieval; MOCK assembler; Claude path;
  citations on every answer. *(done)*
- **Phase 3 — Write-back governance.** Proposal/diff/approval + JSONL audit log,
  with path-traversal and extension safety. *(done)*
- **Phase 4 — Connectors.** Base interface + Slack/Gmail stubs over local
  fixtures; wire into ingestion. *(done)*
- **Phase 5 — CLI + tests + docs.** Argparse subcommands, rich rendering,
  pytest suite (all MOCK), README + this plan. *(done)*
- **Phase 6 — Future.** Real embedding provider, live connectors, hybrid
  retrieval + re-ranking, web UI. *(roadmap)*

## 7. Testing strategy

All tests run in MOCK mode (no network, no key), covering the load-bearing logic:
chunk indexing/packing, deterministic embeddings, retrieval ranking + citations,
the approval gate (no write without approval; write on approval), path-traversal
rejection, audit append/read, connector normalization, and an end-to-end
ingest→ask. Visual CLI output is exercised indirectly via the pipeline functions
the CLI calls.
