"""Human-in-the-loop write-back to the knowledge base.

A write-back proposes creating a *new* note (or appending to an existing one),
shows a unified diff preview, and only writes to disk after explicit human
approval. Every committed write is recorded in the audit log.

Safety properties:
* No write happens without ``approved=True``.
* Target paths are constrained to inside the knowledge-base directory (no
  path traversal out of the KB).
* The diff preview is computed from real before/after content.
"""

from __future__ import annotations

import difflib
from dataclasses import dataclass
from pathlib import Path

from .audit import append_audit


@dataclass(frozen=True)
class WriteProposal:
    """A proposed change to a knowledge-base file, awaiting approval."""

    target_path: Path
    new_content: str
    is_new_file: bool
    before: str  # current file content ("" for a new file)

    @property
    def after(self) -> str:
        if self.is_new_file:
            return self.new_content
        # Append mode: add the new note after a separating blank line.
        sep = "" if self.before.endswith("\n\n") else ("\n" if self.before.endswith("\n") else "\n\n")
        return self.before + sep + self.new_content + "\n"

    def diff(self) -> str:
        """Unified diff of before -> after, for preview."""
        before_lines = self.before.splitlines(keepends=True)
        after_lines = self.after.splitlines(keepends=True)
        label = self.target_path.name
        return "".join(
            difflib.unified_diff(
                before_lines,
                after_lines,
                fromfile=f"a/{label}",
                tofile=f"b/{label}",
            )
        )


class WritebackError(Exception):
    """Raised when a write-back is unsafe or invalid."""


def _resolve_within(kb_dir: Path, filename: str) -> Path:
    """Resolve ``filename`` strictly inside ``kb_dir``; reject traversal."""
    kb_dir = kb_dir.resolve()
    candidate = (kb_dir / filename).resolve()
    if kb_dir != candidate and kb_dir not in candidate.parents:
        raise WritebackError(f"Refusing to write outside the knowledge base: {filename}")
    if candidate.suffix.lower() not in {".md", ".markdown", ".txt"}:
        raise WritebackError(f"Refusing to write non-text knowledge file: {filename}")
    return candidate


def propose_note(kb_dir: Path, filename: str, body: str, title: str | None = None) -> WriteProposal:
    """Build a WriteProposal for a new note (or an append to an existing file).

    Does NOT touch disk. The returned proposal can be previewed and then committed
    via ``commit_proposal`` with explicit approval.
    """
    if not body or not body.strip():
        raise WritebackError("Note body is empty.")
    target = _resolve_within(kb_dir, filename)

    rendered = body.strip()
    if title:
        rendered = f"## {title.strip()}\n\n{rendered}"

    if target.exists():
        before = target.read_text(encoding="utf-8")
        return WriteProposal(target_path=target, new_content=rendered, is_new_file=False, before=before)

    # New file: prepend a synthetic-data banner consistent with the rest of the KB.
    banner = "> Added via the copilot write-back flow (human-approved). Synthetic demo data.\n\n"
    content = banner + rendered + "\n"
    return WriteProposal(target_path=target, new_content=content, is_new_file=True, before="")


def commit_proposal(
    proposal: WriteProposal,
    *,
    approved: bool,
    audit_log: Path,
    actor: str = "cli-user",
) -> dict:
    """Write the proposal to disk **only if approved**, and audit the outcome.

    Returns the audit record. If ``approved`` is False, nothing is written and a
    ``rejected`` event is logged instead.
    """
    if not approved:
        return append_audit(
            audit_log,
            {
                "action": "writeback",
                "status": "rejected",
                "target": proposal.target_path.name,
                "is_new_file": proposal.is_new_file,
                "actor": actor,
            },
        )

    proposal.target_path.parent.mkdir(parents=True, exist_ok=True)
    proposal.target_path.write_text(proposal.after, encoding="utf-8")
    return append_audit(
        audit_log,
        {
            "action": "writeback",
            "status": "committed",
            "target": proposal.target_path.name,
            "is_new_file": proposal.is_new_file,
            "bytes_written": len(proposal.after.encode("utf-8")),
            "actor": actor,
        },
    )
