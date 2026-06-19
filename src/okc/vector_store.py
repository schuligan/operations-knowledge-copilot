"""Vector store wrapper.

Default backend is Chroma (persistent, on-disk). If ``chromadb`` is not installed
or fails to initialise, we transparently fall back to a small in-memory cosine
store so the pipeline and tests still run. The wrapper exposes a tiny interface:
``add`` and ``query`` — both speaking in terms of our Chunk / RetrievedChunk
models, so callers never touch a backend-specific API.
"""

from __future__ import annotations

from pathlib import Path

from .embedding import Embedder
from .models import Chunk, RetrievedChunk

COLLECTION_NAME = "okc_knowledge_base"


def _cosine(a: list[float], b: list[float]) -> float:
    """Cosine similarity for already-(near)-unit vectors; clamped to [0, 1]."""
    dot = sum(x * y for x, y in zip(a, b))
    # Vectors from our embedders are L2-normalized, so dot ≈ cosine.
    if dot < 0.0:
        return 0.0
    return min(1.0, dot)


class InMemoryVectorStore:
    """Dependency-free cosine store. Used as a fallback and in tests."""

    def __init__(self, embedder: Embedder) -> None:
        self._embedder = embedder
        self._chunks: list[Chunk] = []
        self._vectors: list[list[float]] = []

    def add(self, chunks: list[Chunk]) -> None:
        if not chunks:
            return
        vectors = self._embedder.embed([c.text for c in chunks])
        self._chunks.extend(chunks)
        self._vectors.extend(vectors)

    def count(self) -> int:
        return len(self._chunks)

    def query(self, text: str, top_k: int) -> list[RetrievedChunk]:
        if not self._chunks:
            return []
        q = self._embedder.embed([text])[0]
        scored = [
            RetrievedChunk(chunk=chunk, score=_cosine(q, vec))
            for chunk, vec in zip(self._chunks, self._vectors)
        ]
        scored.sort(key=lambda rc: rc.score, reverse=True)
        return scored[:top_k]


class ChromaVectorStore:
    """Persistent Chroma-backed store. We supply our own embeddings explicitly."""

    def __init__(self, embedder: Embedder, persist_dir: Path) -> None:
        import chromadb  # imported lazily so the dep is optional

        self._embedder = embedder
        persist_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(persist_dir))
        # Reset the collection on each ingest so re-ingesting is idempotent.
        try:
            self._client.delete_collection(COLLECTION_NAME)
        except Exception:
            pass  # collection may not exist yet — fine
        self._collection = self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def add(self, chunks: list[Chunk]) -> None:
        if not chunks:
            return
        embeddings = self._embedder.embed([c.text for c in chunks])
        self._collection.add(
            ids=[c.id for c in chunks],
            embeddings=embeddings,
            documents=[c.text for c in chunks],
            metadatas=[{"doc_id": c.doc_id, "chunk_index": c.chunk_index} for c in chunks],
        )

    def count(self) -> int:
        return self._collection.count()

    def query(self, text: str, top_k: int) -> list[RetrievedChunk]:
        if self._collection.count() == 0:
            return []
        q = self._embedder.embed([text])[0]
        n = min(top_k, self._collection.count())
        res = self._collection.query(
            query_embeddings=[q],
            n_results=n,
            include=["documents", "metadatas", "distances"],
        )
        out: list[RetrievedChunk] = []
        ids = res["ids"][0]
        docs = res["documents"][0]
        metas = res["metadatas"][0]
        dists = res["distances"][0]
        for cid, doc, meta, dist in zip(ids, docs, metas, dists):
            # Chroma cosine "distance" is 1 - cosine_similarity.
            score = max(0.0, min(1.0, 1.0 - float(dist)))
            out.append(
                RetrievedChunk(
                    chunk=Chunk(
                        id=cid,
                        doc_id=str(meta["doc_id"]),
                        chunk_index=int(meta["chunk_index"]),
                        text=doc,
                    ),
                    score=score,
                )
            )
        return out


def open_store(
    embedder: Embedder,
    persist_dir: Path,
    prefer_chroma: bool = True,
) -> InMemoryVectorStore | ChromaVectorStore:
    """Open the best available vector store, falling back to in-memory.

    Returns a ChromaVectorStore when chromadb is importable and initialises
    cleanly; otherwise an InMemoryVectorStore. Both satisfy the same add/query
    interface used by retrieval.
    """
    if prefer_chroma:
        try:
            return ChromaVectorStore(embedder, persist_dir)
        except Exception:
            # chromadb missing or failed to init — degrade gracefully.
            pass
    return InMemoryVectorStore(embedder)
