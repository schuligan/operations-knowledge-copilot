"""Shared pytest fixtures. All tests run in MOCK mode — no network, no API key."""

from __future__ import annotations

from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _force_mock_mode(monkeypatch):
    """Ensure no API key leaks in from the environment during tests."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


@pytest.fixture
def kb_dir() -> Path:
    return _REPO_ROOT / "sample_data"


@pytest.fixture
def config(tmp_path, kb_dir):
    """A Config pointed at the real sample KB but writing artifacts to tmp."""
    from okc.config import Config

    return Config(
        provider="anthropic",
        model_id="claude-opus-4-8",
        api_key=None,  # MOCK mode
        kb_dir=kb_dir,
        chroma_dir=tmp_path / "chroma_db",
        audit_log=tmp_path / "audit_log.jsonl",
        top_k=4,
    )
