"""Runtime configuration, loaded from environment variables.

All settings have safe defaults so the app runs with zero configuration in MOCK
mode. Nothing here ever contains a secret value — only the *name* of the env var
that holds the key is referenced.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# Repo root = three levels up from this file (src/okc/config.py -> repo root).
_REPO_ROOT = Path(__file__).resolve().parents[2]

# Default model id. Anthropic's current models are Opus 4.8 / Sonnet 4.6 / Haiku 4.5.
DEFAULT_MODEL_ID = "claude-opus-4-8"
DEFAULT_PROVIDER = "anthropic"
DEFAULT_TOP_K = 4


def _resolve(path_str: str) -> Path:
    """Resolve a possibly-relative path against the repo root."""
    p = Path(path_str)
    return p if p.is_absolute() else (_REPO_ROOT / p)


@dataclass(frozen=True)
class Config:
    """Immutable view of resolved runtime configuration."""

    provider: str
    model_id: str
    api_key: str | None
    kb_dir: Path
    chroma_dir: Path
    audit_log: Path
    top_k: int

    @property
    def mock_mode(self) -> bool:
        """True when no usable API key is present — degrade to deterministic MOCK."""
        return not (self.api_key and self.api_key.strip())


def load_config() -> Config:
    """Build a Config from the current environment. Pure read; never mutates env."""
    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip() or None
    try:
        top_k = int(os.environ.get("OKC_TOP_K", str(DEFAULT_TOP_K)))
    except ValueError:
        top_k = DEFAULT_TOP_K
    top_k = max(1, top_k)

    return Config(
        provider=os.environ.get("MODEL_PROVIDER", DEFAULT_PROVIDER).strip() or DEFAULT_PROVIDER,
        model_id=os.environ.get("MODEL_ID", DEFAULT_MODEL_ID).strip() or DEFAULT_MODEL_ID,
        api_key=api_key,
        kb_dir=_resolve(os.environ.get("OKC_KB_DIR", "sample_data")),
        chroma_dir=_resolve(os.environ.get("OKC_CHROMA_DIR", "chroma_db")),
        audit_log=_resolve(os.environ.get("OKC_AUDIT_LOG", "data/audit_log.jsonl")),
        top_k=top_k,
    )
