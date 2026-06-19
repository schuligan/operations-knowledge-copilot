"""Command-line interface for the Operations Knowledge Copilot.

Subcommands:
    ingest   Load, chunk, embed, and index the knowledge base.
    ask      Ask a natural-language question; get an answer with citations.
    propose  Propose a new note; preview a diff; write back only on approval.
    audit    Show the write-back audit log.

Run with no API key to use deterministic MOCK mode (offline, no secrets).
"""

from __future__ import annotations

import argparse
import sys

from .audit import read_audit
from .config import Config, load_config
from .models import Answer
from .pipeline import ingest

# rich is a hard dependency for nice output, but we degrade to plain print if it
# somehow isn't importable so the CLI never crashes on a rendering import.
try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.syntax import Syntax
    from rich.table import Table

    _console: "Console | None" = Console()
except Exception:  # pragma: no cover - rich is in requirements
    _console = None


def _print(msg: str = "") -> None:
    if _console:
        _console.print(msg)
    else:
        print(msg)


def _banner(cfg: Config) -> None:
    if cfg.mock_mode:
        _print(
            "[bold yellow]\\[MOCK MODE — set ANTHROPIC_API_KEY for real LLM][/bold yellow]"
            if _console
            else "[MOCK MODE — set ANTHROPIC_API_KEY for real LLM]"
        )
    else:
        _print(f"[bold green]\\[LIVE MODE — model {cfg.model_id}][/bold green]" if _console else f"[LIVE MODE — model {cfg.model_id}]")


def _render_answer(ans: Answer) -> None:
    if _console:
        _console.print(Panel(ans.text, title="Answer", border_style="cyan"))
        if ans.citations:
            table = Table(title="Citations", show_lines=False)
            table.add_column("Source", style="bold")
            table.add_column("Score", justify="right")
            table.add_column("Snippet")
            for c in ans.citations:
                table.add_row(c.label, f"{c.score:.3f}", c.snippet)
            _console.print(table)
    else:
        print("\n=== Answer ===")
        print(ans.text)
        if ans.citations:
            print("\n=== Citations ===")
            for c in ans.citations:
                print(f"- {c.label} (score {c.score:.3f}): {c.snippet}")


# --------------------------------------------------------------------------- #
# Subcommand handlers
# --------------------------------------------------------------------------- #


def cmd_ingest(args: argparse.Namespace, cfg: Config) -> int:
    _banner(cfg)
    num_docs, num_chunks = ingest(cfg, include_connectors=args.with_connectors)
    _print(
        f"Ingested [bold]{num_docs}[/bold] documents into "
        f"[bold]{num_chunks}[/bold] chunks."
        if _console
        else f"Ingested {num_docs} documents into {num_chunks} chunks."
    )
    if not args.with_connectors:
        _print("(Add --with-connectors to also pull the Slack/Gmail demo fixtures.)")
    return 0


def cmd_ask(args: argparse.Namespace, cfg: Config) -> int:
    _banner(cfg)
    question = " ".join(args.question).strip()
    if not question:
        _print("Please provide a question.")
        return 2

    # Self-contained path: re-ingest in-memory each call keeps the CLI robust even
    # if the persistent Chroma store isn't available. For large corpora you'd
    # rely on the persisted store from `ingest`; here the synthetic KB is tiny.
    from .pipeline import ask_in_memory

    ans = ask_in_memory(cfg, question, include_connectors=args.with_connectors)
    _render_answer(ans)
    return 0


def cmd_propose(args: argparse.Namespace, cfg: Config) -> int:
    from .writeback import WritebackError, commit_proposal, propose_note

    _banner(cfg)
    body = " ".join(args.body).strip()
    try:
        proposal = propose_note(cfg.kb_dir, args.file, body, title=args.title)
    except WritebackError as exc:
        _print(f"[red]Refused: {exc}[/red]" if _console else f"Refused: {exc}")
        return 2

    kind = "NEW FILE" if proposal.is_new_file else "APPEND"
    _print(f"Proposed write-back ({kind}) to [bold]{proposal.target_path.name}[/bold]:")
    diff_text = proposal.diff() or "(no textual diff)"
    if _console:
        _console.print(Syntax(diff_text, "diff", theme="ansi_dark", word_wrap=True))
    else:
        print(diff_text)

    # Approval gate: --approve flag, else interactive y/n prompt.
    approved = bool(args.approve)
    if not approved:
        try:
            resp = input("Apply this change? [y/N] ").strip().lower()
        except EOFError:
            resp = ""
        approved = resp in {"y", "yes"}

    record = commit_proposal(proposal, approved=approved, audit_log=cfg.audit_log)
    if record["status"] == "committed":
        _print(f"[green]Committed.[/green] Audited at {record['ts']}." if _console else f"Committed. Audited at {record['ts']}.")
    else:
        _print(f"[yellow]Rejected — nothing written.[/yellow] Audited at {record['ts']}." if _console else f"Rejected — nothing written. Audited at {record['ts']}.")
    return 0


def cmd_audit(args: argparse.Namespace, cfg: Config) -> int:
    records = read_audit(cfg.audit_log)
    if not records:
        _print("Audit log is empty (no write-backs yet).")
        return 0
    if _console:
        table = Table(title=f"Audit log ({cfg.audit_log})")
        table.add_column("Timestamp")
        table.add_column("Action")
        table.add_column("Status")
        table.add_column("Target")
        table.add_column("Actor")
        for r in records:
            table.add_row(
                r.get("ts", ""),
                r.get("action", ""),
                r.get("status", ""),
                r.get("target", ""),
                r.get("actor", ""),
            )
        _console.print(table)
    else:
        for r in records:
            print(
                f"{r.get('ts','')} | {r.get('action','')} | {r.get('status','')} "
                f"| {r.get('target','')} | {r.get('actor','')}"
            )
    return 0


# --------------------------------------------------------------------------- #
# Argument parsing
# --------------------------------------------------------------------------- #


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m okc.cli",
        description="Operations Knowledge Copilot — retrieval-augmented team knowledge Q&A.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_ingest = sub.add_parser("ingest", help="Load, chunk, embed, and index the knowledge base.")
    p_ingest.add_argument("--with-connectors", action="store_true", help="Also ingest Slack/Gmail demo fixtures.")
    p_ingest.set_defaults(func=cmd_ingest)

    p_ask = sub.add_parser("ask", help="Ask a question; get an answer with citations.")
    p_ask.add_argument("question", nargs="+", help="The natural-language question.")
    p_ask.add_argument("--with-connectors", action="store_true", help="Include Slack/Gmail demo fixtures in retrieval.")
    p_ask.set_defaults(func=cmd_ask)

    p_propose = sub.add_parser("propose", help="Propose a new note; write back only after approval.")
    p_propose.add_argument("--file", required=True, help="Target knowledge-base filename, e.g. faq-new.md.")
    p_propose.add_argument("--title", default=None, help="Optional section title for the note.")
    p_propose.add_argument("--approve", action="store_true", help="Skip the interactive prompt and approve the write.")
    p_propose.add_argument("body", nargs="+", help="The note body text.")
    p_propose.set_defaults(func=cmd_propose)

    p_audit = sub.add_parser("audit", help="Show the write-back audit log.")
    p_audit.set_defaults(func=cmd_audit)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    cfg = load_config()
    return args.func(args, cfg)


if __name__ == "__main__":
    sys.exit(main())
