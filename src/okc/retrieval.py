"""Retrieval: turn a natural-language question into ranked source chunks."""

from __future__ import annotations

from .models import RetrievedChunk
from .vector_store import ChromaVectorStore, InMemoryVectorStore


def retrieve(
    store: InMemoryVectorStore | ChromaVectorStore,
    question: str,
    top_k: int,
) -> list[RetrievedChunk]:
    """Return the top-k most relevant chunks for ``question``.

    Thin wrapper over the store's ``query`` so callers depend on retrieval, not on
    the storage backend. Empty/whitespace questions return no results.
    """
    if not question or not question.strip():
        return []
    return store.query(question.strip(), top_k=top_k)
