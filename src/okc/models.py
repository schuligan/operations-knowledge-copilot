"""Pydantic data models shared across the pipeline.

Keeping these in one small module avoids circular imports between ingestion,
retrieval, and answer assembly.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class Chunk(BaseModel):
    """A single chunk of a source document, ready to embed and index."""

    id: str = Field(..., description="Stable unique id, e.g. 'runbook-deployment.md#2'.")
    doc_id: str = Field(..., description="Source document filename, e.g. 'runbook-deployment.md'.")
    chunk_index: int = Field(..., ge=0, description="0-based position of this chunk within the doc.")
    text: str = Field(..., min_length=1, description="The chunk text content.")

    @property
    def citation_label(self) -> str:
        """Human-readable citation, e.g. 'runbook-deployment.md#2'."""
        return f"{self.doc_id}#{self.chunk_index}"


class RetrievedChunk(BaseModel):
    """A chunk returned from the vector store, with its similarity score."""

    chunk: Chunk
    score: float = Field(..., description="Similarity score in [0, 1]; higher is more relevant.")


class Citation(BaseModel):
    """A citation attached to an answer, pointing back to a source chunk."""

    doc_id: str
    chunk_index: int
    score: float
    snippet: str = Field(..., description="Short excerpt of the cited chunk.")

    @property
    def label(self) -> str:
        return f"{self.doc_id}#{self.chunk_index}"


class Answer(BaseModel):
    """A question's answer plus the citations that support it."""

    question: str
    text: str
    citations: list[Citation] = Field(default_factory=list)
    mock_mode: bool = Field(..., description="True if produced by the deterministic MOCK answerer.")
