"""Pluggable connectors.

Connectors pull operational knowledge from external systems into a common
``ConnectorDocument`` shape that the ingestion pipeline can consume. The two
connectors shipped here (Slack, Gmail) are **demo stubs**: they read from
synthetic local JSON fixtures, not live APIs. They exist to show the integration
seam, not to talk to a real workspace.
"""

from .base import BaseConnector, ConnectorDocument
from .gmail import GmailConnector
from .slack import SlackConnector

# Registry so the CLI can resolve a connector by name.
CONNECTORS: dict[str, type[BaseConnector]] = {
    "slack": SlackConnector,
    "gmail": GmailConnector,
}

__all__ = [
    "BaseConnector",
    "ConnectorDocument",
    "SlackConnector",
    "GmailConnector",
    "CONNECTORS",
]
