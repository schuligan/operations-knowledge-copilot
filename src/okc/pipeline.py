"""High-level pipeline helpers used by the CLI and tests.

These compose the lower-level modules (chunking, embedding, vector store,
retrieval, answer) into the two main operations: ``ingest`` and ``ask``.
"""

from __future__ import annotations

from .answer import build_answer
from .chunking import chunk_documents, load_documents
from .config import Config
from .connectors import CONNECTORS
from .connectors.base import ConnectorDocument
from .embedding import get_embedder
from .models import Answer, Chunk
from .retrieval import retrieve
from .vector_store import open_store


def _connector_docs_to_text_map(docs: list[ConnectorDocument]) -> dict[str, str]:
    """Turn connector documents into the {doc_id: text} map chunking expects."""
    return {doc.doc_id: doc.text for doc in docs}


def ingest(cfg: Config, include_connectors: bool = False) -> tuple[int, int]:
    """Load + chunk + embed + index the knowledge base.

    Returns ``(num_documents, num_chunks)``. When ``include_connectors`` is True,
    the demo Slack/Gmail fixtures are also pulled in and indexed alongside the
    markdown docs.
    """
    docs = load_documents(cfg.kb_dir)

    if include_connectors:
        fixtures_dir = cfg.kb_dir / "connector_fixtures"
        fixture_files = {
            "slack": fixtures_dir / "slack_messages.json",
            "gmail": fixtures_dir / "gmail_threads.json",
        }
        for name, connector_cls in CONNECTORS.items():
            fixture = fixture_files.get(name)
            if fixture and fixture.exists():
                connector = connector_cls(fixture)
                docs.update(_connector_docs_to_text_map(connector.fetch()))

    chunks: list[Chunk] = chunk_documents(docs)
    embedder = get_embedder(cfg.mock_mode)
    store = open_store(embedder, cfg.chroma_dir)
    store.add(chunks)
    return len(docs), len(chunks)


def ask(cfg: Config, question: str) -> Answer:
    """Retrieve relevant chunks for ``question`` and build an answer with citations.

    Assumes ``ingest`` has already populated the persistent store. For the
    in-memory fallback (no chromadb), this re-opens an empty store; callers that
    need a single in-process flow should use ``ask_in_memory``.
    """
    embedder = get_embedder(cfg.mock_mode)
    store = open_store(embedder, cfg.chroma_dir)
    retrieved = retrieve(store, question, cfg.top_k)
    return build_answer(question, retrieved, cfg)


def ask_in_memory(cfg: Config, question: str, include_connectors: bool = False) -> Answer:
    """Self-contained ingest+ask in one process, using an in-memory store.

    Used by tests and as a fallback path when no persistent backend is available.
    """
    from .vector_store import InMemoryVectorStore

    docs = load_documents(cfg.kb_dir)
    if include_connectors:
        fixtures_dir = cfg.kb_dir / "connector_fixtures"
        for name, connector_cls in CONNECTORS.items():
            fixture = fixtures_dir / (
                "slack_messages.json" if name == "slack" else "gmail_threads.json"
            )
            if fixture.exists():
                docs.update(_connector_docs_to_text_map(connector_cls(fixture).fetch()))

    chunks = chunk_documents(docs)
    embedder = get_embedder(cfg.mock_mode)
    store = InMemoryVectorStore(embedder)
    store.add(chunks)
    retrieved = retrieve(store, question, cfg.top_k)
    return build_answer(question, retrieved, cfg)
