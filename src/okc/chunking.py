"""Document loading and chunking.

Chunking strategy: split markdown on blank-line paragraph boundaries, then pack
paragraphs greedily into chunks of up to ``max_chars`` characters. This keeps
related sentences together and respects markdown structure without needing a
heavyweight parser. Headings are kept attached to the paragraph that follows.
"""

from __future__ import annotations

from pathlib import Path

from .models import Chunk

DEFAULT_MAX_CHARS = 700


def split_paragraphs(text: str) -> list[str]:
    """Split text into non-empty, stripped paragraphs on blank-line boundaries."""
    raw_blocks = text.replace("\r\n", "\n").split("\n\n")
    return [block.strip() for block in raw_blocks if block.strip()]


def chunk_text(
    text: str,
    doc_id: str,
    max_chars: int = DEFAULT_MAX_CHARS,
) -> list[Chunk]:
    """Chunk a single document's text into a list of Chunk objects.

    Paragraphs are packed greedily up to ``max_chars``. A paragraph longer than
    ``max_chars`` becomes its own chunk rather than being split mid-sentence.
    """
    paragraphs = split_paragraphs(text)
    chunks: list[Chunk] = []
    buffer: list[str] = []
    buffer_len = 0

    def flush() -> None:
        nonlocal buffer, buffer_len
        if not buffer:
            return
        index = len(chunks)
        chunks.append(
            Chunk(
                id=f"{doc_id}#{index}",
                doc_id=doc_id,
                chunk_index=index,
                text="\n\n".join(buffer),
            )
        )
        buffer = []
        buffer_len = 0

    for para in paragraphs:
        para_len = len(para)
        # Start a new chunk if adding this paragraph would overflow the buffer.
        if buffer and buffer_len + para_len + 2 > max_chars:
            flush()
        buffer.append(para)
        buffer_len += para_len + 2

    flush()
    return chunks


def load_documents(kb_dir: Path) -> dict[str, str]:
    """Load all markdown/text docs in ``kb_dir`` into a {filename: text} mapping.

    Subdirectories (e.g. connector_fixtures/) are intentionally skipped — only
    top-level knowledge-base documents are ingested.
    """
    if not kb_dir.exists():
        raise FileNotFoundError(f"Knowledge base directory not found: {kb_dir}")

    docs: dict[str, str] = {}
    for path in sorted(kb_dir.iterdir()):
        if not path.is_file():
            continue
        if path.suffix.lower() not in {".md", ".markdown", ".txt"}:
            continue
        docs[path.name] = path.read_text(encoding="utf-8")
    return docs


def chunk_documents(
    docs: dict[str, str],
    max_chars: int = DEFAULT_MAX_CHARS,
) -> list[Chunk]:
    """Chunk every document in a {filename: text} mapping into a flat chunk list."""
    all_chunks: list[Chunk] = []
    for doc_id, text in docs.items():
        all_chunks.extend(chunk_text(text, doc_id, max_chars=max_chars))
    return all_chunks
