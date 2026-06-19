"""Gmail connector — DEMO STUB.

Reads a synthetic local JSON fixture (sample_data/connector_fixtures/
gmail_threads.json) and normalizes each thread into a ConnectorDocument.
This is NOT a real Gmail client — it never touches the network.
"""

from __future__ import annotations

import json

from .base import BaseConnector, ConnectorDocument


class GmailConnector(BaseConnector):
    name = "gmail"
    is_demo_stub = True

    def fetch(self) -> list[ConnectorDocument]:
        data = json.loads(self.fixture_path.read_text(encoding="utf-8"))
        docs: list[ConnectorDocument] = []
        for thread in data.get("threads", []):
            subject = thread.get("subject", "(no subject)")
            sender = thread.get("from", "unknown")
            body = thread.get("body", "").strip()
            text = f"Subject: {subject}\nFrom: {sender}\n\n{body}"
            docs.append(
                ConnectorDocument(
                    source=self.name,
                    doc_id=f"gmail:{thread.get('id', 'unknown')}",
                    title=subject,
                    text=text,
                )
            )
        return docs
