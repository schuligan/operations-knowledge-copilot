"""Tests for document loading and chunking."""

from __future__ import annotations

from okc.chunking import chunk_documents, chunk_text, load_documents, split_paragraphs


def test_split_paragraphs_drops_blank_blocks():
    text = "First para.\n\n\n\nSecond para.\n\n   \n\nThird."
    paras = split_paragraphs(text)
    assert paras == ["First para.", "Second para.", "Third."]


def test_chunk_text_assigns_sequential_indices_and_ids():
    text = "\n\n".join(f"Paragraph number {i} with some words." for i in range(6))
    chunks = chunk_text(text, doc_id="doc.md", max_chars=80)

    # Indices are 0-based and sequential.
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))
    # IDs and citation labels follow the doc#index convention.
    assert chunks[0].id == "doc.md#0"
    assert chunks[0].citation_label == "doc.md#0"
    # Every chunk knows its source document.
    assert all(c.doc_id == "doc.md" for c in chunks)


def test_chunk_text_respects_max_chars_packing():
    # Two short paragraphs should pack together under a generous max_chars...
    small = chunk_text("AAAA\n\nBBBB", doc_id="d.md", max_chars=1000)
    assert len(small) == 1
    # ...and split apart under a tight max_chars.
    big = chunk_text("AAAA\n\nBBBB", doc_id="d.md", max_chars=5)
    assert len(big) == 2


def test_load_documents_reads_only_top_level_markdown(kb_dir):
    docs = load_documents(kb_dir)
    # The synthetic KB ships several markdown docs.
    assert "runbook-incident-response.md" in docs
    assert "faq-on-call.md" in docs
    # Connector fixtures live in a subdirectory and must NOT be loaded as docs.
    assert not any(name.endswith(".json") for name in docs)


def test_chunk_documents_produces_chunks_for_every_doc(kb_dir):
    docs = load_documents(kb_dir)
    chunks = chunk_documents(docs)
    assert len(chunks) > len(docs)  # each doc yields at least one chunk
    assert {c.doc_id for c in chunks} == set(docs)
