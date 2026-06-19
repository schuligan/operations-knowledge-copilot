"""End-to-end pipeline tests in MOCK mode (ingest + ask, with connectors)."""

from __future__ import annotations

from okc.pipeline import ask_in_memory


def test_ask_in_memory_runs_fully_offline(config):
    ans = ask_in_memory(config, "What severity pages the on-call?")
    assert ans.mock_mode is True
    assert ans.text
    assert ans.citations


def test_connectors_enrich_retrieval(config):
    # The change-freeze info only exists in the Gmail fixture, not the markdown KB.
    ans = ask_in_memory(
        config,
        "Is there a change freeze at end of quarter?",
        include_connectors=True,
    )
    docs = {c.doc_id for c in ans.citations}
    assert any(d.startswith("gmail:") for d in docs)


def test_config_mock_mode_detection(config):
    assert config.mock_mode is True
