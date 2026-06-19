"""Base connector interface."""

from __future__ import annotations

import abc
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ConnectorDocument:
    """A normalized document pulled from an external source.

    ``source`` identifies the connector (e.g. "slack"), ``doc_id`` is a stable id
    within that source, and ``text`` is plain-text content ready for chunking.
    """

    source: str
    doc_id: str
    title: str
    text: str


class BaseConnector(abc.ABC):
    """Interface every connector implements.

    Real implementations would authenticate against a remote API. These demo
    stubs read from a local JSON fixture instead — see ``SlackConnector`` and
    ``GmailConnector``.
    """

    #: Short stable name, e.g. "slack". Used as the registry key and source tag.
    name: str = "base"

    #: Set True for stubs that read fixtures rather than calling a live API.
    is_demo_stub: bool = True

    def __init__(self, fixture_path: Path) -> None:
        self.fixture_path = fixture_path

    @abc.abstractmethod
    def fetch(self) -> list[ConnectorDocument]:
        """Return normalized documents from the source."""
        raise NotImplementedError
