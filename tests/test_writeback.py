"""Tests for the human-in-the-loop write-back flow and audit log."""

from __future__ import annotations

import pytest

from okc.audit import append_audit, read_audit
from okc.writeback import WritebackError, commit_proposal, propose_note


def test_propose_new_file_does_not_touch_disk(tmp_path):
    kb = tmp_path / "kb"
    kb.mkdir()
    proposal = propose_note(kb, "faq-new.md", "A brand new note body.")
    assert proposal.is_new_file is True
    # Proposing must NOT create the file.
    assert not (kb / "faq-new.md").exists()
    # The diff preview is non-empty.
    assert "faq-new.md" in proposal.diff()


def test_commit_requires_approval(tmp_path):
    kb = tmp_path / "kb"
    kb.mkdir()
    audit = tmp_path / "audit.jsonl"
    proposal = propose_note(kb, "faq-new.md", "Body text here.")

    # Not approved -> nothing written, logged as rejected.
    record = commit_proposal(proposal, approved=False, audit_log=audit)
    assert record["status"] == "rejected"
    assert not (kb / "faq-new.md").exists()


def test_commit_writes_only_when_approved(tmp_path):
    kb = tmp_path / "kb"
    kb.mkdir()
    audit = tmp_path / "audit.jsonl"
    proposal = propose_note(kb, "faq-new.md", "Approved body.", title="New Section")

    record = commit_proposal(proposal, approved=True, audit_log=audit)
    assert record["status"] == "committed"
    written = (kb / "faq-new.md").read_text(encoding="utf-8")
    assert "Approved body." in written
    assert "## New Section" in written


def test_append_to_existing_file_preserves_original(tmp_path):
    kb = tmp_path / "kb"
    kb.mkdir()
    existing = kb / "faq.md"
    existing.write_text("# FAQ\n\nOriginal content.\n", encoding="utf-8")
    audit = tmp_path / "audit.jsonl"

    proposal = propose_note(kb, "faq.md", "Appended note.")
    assert proposal.is_new_file is False
    commit_proposal(proposal, approved=True, audit_log=audit)

    text = existing.read_text(encoding="utf-8")
    assert "Original content." in text
    assert "Appended note." in text


def test_path_traversal_is_rejected(tmp_path):
    kb = tmp_path / "kb"
    kb.mkdir()
    with pytest.raises(WritebackError):
        propose_note(kb, "../escape.md", "malicious")


def test_non_text_extension_is_rejected(tmp_path):
    kb = tmp_path / "kb"
    kb.mkdir()
    with pytest.raises(WritebackError):
        propose_note(kb, "note.exe", "nope")


def test_empty_body_is_rejected(tmp_path):
    kb = tmp_path / "kb"
    kb.mkdir()
    with pytest.raises(WritebackError):
        propose_note(kb, "note.md", "   ")


def test_audit_log_appends_and_reads_back(tmp_path):
    audit = tmp_path / "nested" / "audit.jsonl"  # parent dir created on demand
    append_audit(audit, {"action": "writeback", "status": "committed", "target": "a.md"})
    append_audit(audit, {"action": "writeback", "status": "rejected", "target": "b.md"})

    records = read_audit(audit)
    assert len(records) == 2
    assert records[0]["target"] == "a.md"
    assert records[1]["status"] == "rejected"
    # Every record carries a UTC timestamp.
    assert all("ts" in r for r in records)


def test_read_audit_missing_file_returns_empty(tmp_path):
    assert read_audit(tmp_path / "does-not-exist.jsonl") == []
