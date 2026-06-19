"""Slack connector — DEMO STUB.

Reads a synthetic local JSON fixture (sample_data/connector_fixtures/
slack_messages.json) and normalizes each message into a ConnectorDocument.
This is NOT a real Slack client — it never touches the network.
"""

from __future__ import annotations

import json

from .base import BaseConnector, ConnectorDocument


class SlackConnector(BaseConnector):
    name = "slack"
    is_demo_stub = True

    def fetch(self) -> list[ConnectorDocument]:
        data = json.loads(self.fixture_path.read_text(encoding="utf-8"))
        channel = data.get("channel", "unknown")
        docs: list[ConnectorDocument] = []
        for msg in data.get("messages", []):
            text = f"{msg.get('user', 'unknown')} in #{channel}: {msg.get('text', '').strip()}"
            docs.append(
                ConnectorDocument(
                    source=self.name,
                    doc_id=f"slack:{msg.get('id', 'unknown')}",
                    title=f"Slack message in #{channel}",
                    text=text,
                )
            )
        return docs
