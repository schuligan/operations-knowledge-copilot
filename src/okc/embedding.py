"""Embedding abstraction with a deterministic, offline MOCK fallback.

The ``Embedder`` protocol lets the vector store stay provider-agnostic. In MOCK
mode we use ``HashingEmbedder`` — a fully deterministic bag-of-words hashing
embedder that needs no network and no API key, so the whole pipeline (and CI)
runs with zero secrets.

Note on the real path: Anthropic does not ship a first-party embeddings endpoint,
so a production deployment would plug a real embedding provider in behind this
same protocol. The hashing embedder is good enough to demonstrate retrieval
ranking on the synthetic corpus while keeping the repo runnable offline.
"""

from __future__ import annotations

import hashlib
import math
import re
from typing import Protocol

_TOKEN_RE = re.compile(r"[a-z0-9]+")


class Embedder(Protocol):
    """Anything that can turn texts into fixed-length unit vectors."""

    dim: int

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts into a list of vectors."""
        ...


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


class HashingEmbedder:
    """Deterministic feature-hashing embedder (the MOCK / offline default).

    Each token is hashed into one of ``dim`` buckets and its count accumulated;
    the resulting vector is L2-normalized. Two texts sharing vocabulary land close
    in cosine space, which is enough to make retrieval meaningful on the synthetic
    knowledge base — with no model download and no network call.
    """

    def __init__(self, dim: int = 512) -> None:
        if dim <= 0:
            raise ValueError("dim must be positive")
        self.dim = dim

    def _bucket(self, token: str) -> int:
        digest = hashlib.sha1(token.encode("utf-8")).digest()
        return int.from_bytes(digest[:4], "big") % self.dim

    def _embed_one(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        for token in _tokenize(text):
            vec[self._bucket(token)] += 1.0
        norm = math.sqrt(sum(v * v for v in vec))
        if norm == 0.0:
            return vec  # all-zeros: empty/punctuation-only text
        return [v / norm for v in vec]

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(t) for t in texts]


def get_embedder(mock_mode: bool, dim: int = 512) -> Embedder:
    """Return the embedder for the current mode.

    Today both modes use the deterministic ``HashingEmbedder`` so the repo runs
    identically offline. The boolean is kept in the signature so a real embedding
    provider can be swapped in for ``mock_mode=False`` without touching callers.
    """
    return HashingEmbedder(dim=dim)
