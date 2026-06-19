"""Tests for embedding, the in-memory vector store, retrieval, and citations."""

from __future__ import annotations

from okc.chunking import chunk_documents, load_documents
from okc.embedding import HashingEmbedder
from okc.pipeline import ask_in_memory
from okc.retrieval import retrieve
from okc.vector_store import InMemoryVectorStore


def _build_store(kb_dir) -> InMemoryVectorStore:
    docs = load_documents(kb_dir)
    chunks = chunk_documents(docs)
    store = InMemoryVectorStore(HashingEmbedder(dim=512))
    store.add(chunks)
    return store


def test_hashing_embedder_is_deterministic():
    emb = HashingEmbedder(dim=256)
    a = emb.embed(["incident response on-call paging"])
    b = emb.embed(["incident response on-call paging"])
    assert a == b
    # Unit-normalized.
    norm = sum(x * x for x in a[0]) ** 0.5
    assert abs(norm - 1.0) < 1e-6


def test_retrieval_returns_top_k_ranked(kb_dir):
    store = _build_store(kb_dir)
    results = retrieve(store, "How do I roll back a deployment?", top_k=3)
    assert 0 < len(results) <= 3
    # Scores are sorted descending.
    scores = [r.score for r in results]
    assert scores == sorted(scores, reverse=True)


def test_retrieval_surfaces_relevant_document(kb_dir):
    store = _build_store(kb_dir)
    results = retrieve(store, "What is the backup retention period?", top_k=4)
    docs = {r.chunk.doc_id for r in results}
    # The backup runbook should appear for a backup-retention question.
    assert "runbook-database-backup.md" in docs


def test_empty_question_returns_no_results(kb_dir):
    store = _build_store(kb_dir)
    assert retrieve(store, "   ", top_k=4) == []


def test_answer_includes_citations_pointing_to_sources(config):
    ans = ask_in_memory(config, "When do I escalate to the engineering manager?")
    assert ans.mock_mode is True
    assert ans.citations, "an answer with retrieved context must carry citations"
    # Each citation points back to a concrete doc#chunk with a score and snippet.
    for c in ans.citations:
        assert c.doc_id
        assert c.chunk_index >= 0
        assert 0.0 <= c.score <= 1.0
        assert c.snippet
    # The MOCK banner must be present and honest about the mode.
    assert "MOCK" in ans.text


def test_answer_text_references_a_citation_label(config):
    ans = ask_in_memory(config, "How long is an on-call shift?")
    labels = {c.label for c in ans.citations}
    # The MOCK assembler tags each bullet with its source label.
    assert any(label in ans.text for label in labels)
