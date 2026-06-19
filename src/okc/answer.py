"""Answer assembly with citations.

Two paths:

* MOCK mode (no API key): a deterministic, honest assembler that stitches the
  retrieved chunks together and labels every fact with its source. It does not
  pretend to be an LLM — it clearly states it is MOCK output.
* Real mode (ANTHROPIC_API_KEY set): the retrieved chunks are passed to Claude as
  grounded context with an instruction to answer *only* from that context and to
  cite sources. Default model id ``claude-opus-4-8``.

Both paths return the same ``Answer`` model, so the CLI renders them identically.
"""

from __future__ import annotations

from .config import Config
from .models import Answer, Citation, RetrievedChunk

_SNIPPET_CHARS = 200

_SYSTEM_PROMPT = (
    "You are the Acme Ops knowledge copilot. Answer the user's question using "
    "ONLY the provided context snippets, which come from the team's internal "
    "runbooks and FAQs. If the answer is not in the context, say you don't have "
    "that information. Cite the source of each fact inline using its label in "
    "square brackets, e.g. [runbook-deployment.md#2]. Be concise and operational."
)


def _snippet(text: str) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= _SNIPPET_CHARS else flat[: _SNIPPET_CHARS - 1].rstrip() + "…"


def _to_citations(retrieved: list[RetrievedChunk]) -> list[Citation]:
    return [
        Citation(
            doc_id=rc.chunk.doc_id,
            chunk_index=rc.chunk.chunk_index,
            score=round(rc.score, 4),
            snippet=_snippet(rc.chunk.text),
        )
        for rc in retrieved
    ]


def _format_context(retrieved: list[RetrievedChunk]) -> str:
    blocks = []
    for rc in retrieved:
        blocks.append(f"[{rc.chunk.citation_label}]\n{rc.chunk.text}")
    return "\n\n".join(blocks)


def _mock_answer(question: str, retrieved: list[RetrievedChunk]) -> Answer:
    """Deterministic, honest answer assembled from retrieved chunks."""
    citations = _to_citations(retrieved)
    if not retrieved:
        return Answer(
            question=question,
            text=(
                "[MOCK] I couldn't find anything relevant in the knowledge base "
                "for that question. Try rephrasing, or run `ingest` first."
            ),
            citations=[],
            mock_mode=True,
        )

    lines = [
        "[MOCK ANSWER — set ANTHROPIC_API_KEY for a real LLM-synthesized response]",
        "",
        "Based on the most relevant knowledge-base passages:",
        "",
    ]
    for rc in retrieved:
        lines.append(f"- {_snippet(rc.chunk.text)} [{rc.chunk.citation_label}]")
    return Answer(
        question=question,
        text="\n".join(lines),
        citations=citations,
        mock_mode=True,
    )


def _real_answer(question: str, retrieved: list[RetrievedChunk], cfg: Config) -> Answer:
    """LLM-synthesized answer grounded in the retrieved chunks (Anthropic)."""
    import anthropic

    client = anthropic.Anthropic(api_key=cfg.api_key)
    context = _format_context(retrieved)
    user_prompt = (
        f"Context snippets:\n\n{context}\n\n"
        f"Question: {question}\n\n"
        "Answer using only the context above, citing sources inline."
    )

    # Streaming keeps us under HTTP timeouts for larger outputs; we just need the
    # final assembled message here.
    with client.messages.stream(
        model=cfg.model_id,
        max_tokens=1024,
        system=_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    ) as stream:
        message = stream.get_final_message()

    text = "".join(block.text for block in message.content if block.type == "text").strip()
    return Answer(
        question=question,
        text=text,
        citations=_to_citations(retrieved),
        mock_mode=False,
    )


def build_answer(question: str, retrieved: list[RetrievedChunk], cfg: Config) -> Answer:
    """Produce an Answer for ``question`` from the retrieved chunks.

    Falls back to the MOCK assembler whenever there is no API key, or if the real
    LLM call raises (so the tool never hard-fails on a transient API error).
    """
    if cfg.mock_mode:
        return _mock_answer(question, retrieved)
    try:
        return _real_answer(question, retrieved, cfg)
    except Exception as exc:  # noqa: BLE001 — degrade gracefully, never crash the CLI
        fallback = _mock_answer(question, retrieved)
        note = f"[Real LLM call failed: {type(exc).__name__}; showing MOCK answer instead]"
        return fallback.model_copy(update={"text": note + "\n\n" + fallback.text})
