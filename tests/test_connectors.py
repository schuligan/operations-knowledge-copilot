"""Tests for the demo connector stubs (Slack, Gmail) reading local fixtures."""

from __future__ import annotations

from pathlib import Path

from okc.connectors import CONNECTORS, GmailConnector, SlackConnector

_FIXTURES = Path(__file__).resolve().parents[1] / "sample_data" / "connector_fixtures"


def test_registry_exposes_both_connectors():
    assert set(CONNECTORS) == {"slack", "gmail"}


def test_slack_connector_normalizes_messages():
    conn = SlackConnector(_FIXTURES / "slack_messages.json")
    assert conn.is_demo_stub is True
    docs = conn.fetch()
    assert docs, "fixture should yield at least one message"
    first = docs[0]
    assert first.source == "slack"
    assert first.doc_id.startswith("slack:")
    assert first.text  # non-empty normalized text


def test_gmail_connector_normalizes_threads():
    conn = GmailConnector(_FIXTURES / "gmail_threads.json")
    docs = conn.fetch()
    assert docs
    first = docs[0]
    assert first.source == "gmail"
    assert first.doc_id.startswith("gmail:")
    assert "Subject:" in first.text
