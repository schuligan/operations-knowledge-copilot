# Operations Knowledge Copilot

[![ci](https://github.com/schuligan/operations-knowledge-copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/schuligan/operations-knowledge-copilot/actions/workflows/ci.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![python](https://img.shields.io/badge/python-3.11+-3776AB.svg)](https://www.python.org/)

**Ask your team's runbooks in plain English and get cited answers — with a human-approved write-back loop so the knowledge base improves over time.**

Operations teams bury their know-how in scattered runbooks, FAQs, Slack threads, and email. New on-call engineers re-ask the same questions; tribal knowledge walks out the door when people leave. This is a small, clean-room retrieval-augmented copilot for a fictional **Acme Ops** team that:

- ingests a markdown knowledge base into a local vector store,
- answers natural-language questions **with citations** (which doc + chunk each fact came from),
- proposes new notes back into the KB behind an **explicit human approval gate**, logging every write to an audit trail,
- pulls from pluggable **connectors** (Slack, Gmail) as demo stubs.

It runs **fully offline with zero secrets** in a clearly-labeled MOCK mode, and upgrades to real Claude-synthesized answers the moment you set an API key.

---

## Architecture

```mermaid
flowchart TD
    subgraph Sources
        KB[Markdown KB<br/>sample_data/*.md]
        SL[Slack connector<br/>stub fixture]
        GM[Gmail connector<br/>stub fixture]
    end

    KB --> CH[Chunking<br/>paragraph-packed]
    SL --> CH
    GM --> CH

    CH --> EM[Embedder<br/>HashingEmbedder = MOCK / offline]
    EM --> VS[(Vector store<br/>Chroma, in-memory fallback)]

    Q[User question] --> RET[Retrieval<br/>top-k cosine]
    VS --> RET
    RET --> ANS{Answerer}
    ANS -->|no API key| MOCK[MOCK assembler<br/>honest, deterministic]
    ANS -->|ANTHROPIC_API_KEY set| LLM[Claude<br/>claude-opus-4-8]
    MOCK --> OUT[Answer + Citations]
    LLM --> OUT

    P[propose new note] --> DIFF[Diff preview]
    DIFF --> GATE{Approved?}
    GATE -->|yes| WB[Write to KB]
    GATE -->|no| SKIP[Discard]
    WB --> AUD[(Audit log<br/>JSONL)]
    SKIP --> AUD
```

---

## Quickstart

Requires Python 3.11+.

```bash
# 1. Clone, then create an environment
python3 -m venv .venv && source .venv/bin/activate

# 2. Install (editable install puts the `okc` package on your path)
pip install -r requirements.txt
pip install -e .
#    (dev/test extras: pip install -r requirements-dev.txt)

# 3. Ingest the synthetic Acme Ops knowledge base
python -m okc.cli ingest --with-connectors

# 4. Ask a question — runs offline in MOCK mode with no API key
python -m okc.cli ask "How do I roll back a deployment?"
```

> If `ANTHROPIC_API_KEY` is not set, you'll see a clear
> `[MOCK MODE — set ANTHROPIC_API_KEY for real LLM]` banner and a deterministic,
> honest answer assembled from the retrieved chunks. Set the key (`cp .env.example .env`
> and fill it in, or `export ANTHROPIC_API_KEY=...`) to get Claude-synthesized
> answers grounded in the same retrieved context.

The editable install also exposes an `okc` console script, so `okc ask "..."`
works as a shorthand for `python -m okc.cli ask "..."`.

---

## Example prompts & expected output shape

**1. Operational lookup**

```bash
python -m okc.cli ask "What severity level pages the on-call engineer?"
```
```
[MOCK MODE — set ANTHROPIC_API_KEY for real LLM]
╭─ Answer ───────────────────────────────────────────────╮
│ [MOCK ANSWER — set ANTHROPIC_API_KEY ...]               │
│ Based on the most relevant knowledge-base passages:     │
│ - SEV1 and SEV2 page the on-call engineer ...           │
│   [runbook-incident-response.md#2]                      │
╰────────────────────────────────────────────────────────╯
 Citations
 Source                            Score   Snippet
 runbook-incident-response.md#2    0.41    SEV1 and SEV2 page ...
```

**2. Connector-sourced fact** (only in the Gmail fixture)

```bash
python -m okc.cli ask --with-connectors "Is there a change freeze at end of quarter?"
# → cites gmail:gml-1001 alongside any relevant runbook chunks
```

**3. Human-in-the-loop write-back**

```bash
python -m okc.cli propose --file faq-on-call.md --title "Holiday coverage" \
  "Over public holidays, on-call coverage is arranged a week in advance."
# → prints a unified diff, then prompts: Apply this change? [y/N]
#   Add --approve to skip the prompt. Every outcome is audited.

python -m okc.cli audit   # → table of committed / rejected write-backs
```

Expected answer shape (every `ask`): a single answer block plus a citations
table where each row is `doc#chunk`, a similarity score in `[0,1]`, and a
snippet. In MOCK mode the answer is explicitly labelled; in live mode it's
Claude's synthesis of the same cited context.

---

## Tech stack

- **Python 3.11+**, standard-library-first.
- **chromadb** — default persistent vector store (transparent in-memory fallback if absent).
- **anthropic** — Claude SDK, used only when an API key is present (`claude-opus-4-8` default).
- **pydantic** — typed chunk / citation / answer models.
- **rich** — CLI tables, panels, and diff rendering.
- **pytest** — tests run fully in MOCK mode, no network.

Provider-agnostic config via env (`MODEL_PROVIDER`, `MODEL_ID`); the embedder
and answerer sit behind small interfaces so other backends can be added.

---

## Roadmap

- [x] Markdown ingestion, chunking, embedding, vector index
- [x] Retrieval with citations (doc + chunk)
- [x] MOCK mode (deterministic embedder + honest answer assembly, zero secrets)
- [x] Real Claude answer path (grounded, citation-instructed)
- [x] Human-in-the-loop write-back with diff preview + approval gate
- [x] Append-only JSONL audit log
- [x] Slack + Gmail connector stubs (local fixtures)
- [ ] Real embedding provider behind the `Embedder` interface
- [ ] Live connector implementations (OAuth, incremental sync)
- [ ] Re-ranking and hybrid (keyword + vector) retrieval
- [ ] Web UI over the same pipeline

---

## About

Personal project, built with Claude Code (AI-assisted). It demonstrates RAG,
citation, and human-in-the-loop write-back **patterns**, not production scale —
the embedder is a deterministic hashing stand-in and the connectors are stubs.
**All sample data is synthetic**; "Acme Ops", `example.com`, and teammates
"Alex"/"Jordan" are invented. No real employer, customer, or secret data is used.

## Origin

This is a **clean-room, generic version** of tooling I build and use locally for real operational and process work. The internal originals stay private; this public version is sanitized — synthetic data only, no proprietary logic — and generalized so anyone (including me) can reuse it via [Claude Code](https://claude.com/claude-code). Built and maintained AI-assisted.
