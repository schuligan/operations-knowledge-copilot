"""Operations Knowledge Copilot (okc).

A retrieval-augmented team knowledge copilot for a fictional "Acme Ops" team.

Runs fully offline in MOCK mode when no ANTHROPIC_API_KEY is set: a deterministic
local hashing embedder stands in for a real embedding model, and answers are
assembled honestly from retrieved chunks. Set ANTHROPIC_API_KEY for real LLM
answers.
"""

__version__ = "0.1.0"
