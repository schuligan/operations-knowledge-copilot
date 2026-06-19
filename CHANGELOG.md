# Changelog

All notable changes to this project are documented here.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Continuous integration (GitHub Actions): `ruff` + `pytest` on Python 3.11 and 3.12, with a status badge.

## [0.1.0] - 2026-06-19

### Added
- Retrieval-augmented copilot: ingest Markdown docs, chunk, embed, and retrieve with citations.
- Offline mock mode (deterministic hashing embedder) so the full pipeline runs with no API key; Claude-powered answers when a key is set.
- Human-in-the-loop write-back: propose a note change, review a unified diff, approve, and append to a JSONL audit log.
- Pluggable connector stubs (Slack, Gmail) over synthetic fixtures.
- `okc` CLI: `ingest`, `ask`, `propose`, `audit`.
