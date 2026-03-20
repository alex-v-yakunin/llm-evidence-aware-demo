"""Open (non-canonical) queries: synthesize an answer from ``selected_context``.

Canonical demo queries (Q1–Q3) use registry-driven claims in ``evidence.selector``.
For any other question, retrieval still runs; this module optionally calls the
local OpenAI-compatible API (LM Studio) to produce a short grounded answer, or
falls back to a deterministic excerpt list when the LLM is disabled or unreachable.

Phase 16: temperature is frozen to 0.0 and seed to 42 for maximum output
determinism. The ``seed`` field is passed to the server; servers that do not
support it (older LM Studio / Ollama versions) silently ignore it.
"""

from __future__ import annotations

import json
import os
from typing import Any

import httpx

from config.demo_config import LLM_SEED, LLM_TEMPERATURE
from observability.tracer import get_tracer

# ---------------------------------------------------------------------------
# Settings (env — see .env.example)
# ---------------------------------------------------------------------------


def open_query_llm_enabled() -> bool:
    return os.environ.get("OPEN_QUERY_LLM_ENABLED", "true").lower() in (
        "1",
        "true",
        "yes",
    )


def _lm_config() -> tuple[str, str, str]:
    base = os.environ.get("LM_STUDIO_BASE_URL", "http://localhost:1234/v1").rstrip("/")
    model = os.environ.get("LM_STUDIO_MODEL", "local-model")
    key = os.environ.get("LM_STUDIO_API_KEY", "not-needed")
    return base, model, key


def _timeout_seconds() -> float:
    try:
        return float(os.environ.get("OPEN_QUERY_LLM_TIMEOUT_SEC", "90"))
    except ValueError:
        return 90.0


# ---------------------------------------------------------------------------
# Context packing
# ---------------------------------------------------------------------------


def _excerpt_from_item(item: dict[str, Any], max_len: int = 600) -> str:
    chunks = item.get("chunks") or []
    if chunks and isinstance(chunks[0], dict):
        raw = str(chunks[0].get("text", ""))
    else:
        raw = str(item.get("text", ""))
    raw = raw.strip()
    if len(raw) > max_len:
        return raw[: max_len - 1] + "…"
    return raw


def pack_context_for_prompt(selected_context: list[dict[str, Any]], max_items: int = 10) -> str:
    """Build a plain-text block of doc ids + excerpts for the LLM user message."""
    blocks: list[str] = []
    for i, item in enumerate(selected_context[:max_items]):
        doc_id = item.get("doc_id") or item.get("chunk_id", f"item-{i}")
        dtype = item.get("doc_type", "")
        header = f"[{doc_id}]" + (f" ({dtype})" if dtype else "")
        excerpt = _excerpt_from_item(item)
        blocks.append(f"{header}\n{excerpt or '(no text in context item)'}\n")
    return "\n---\n".join(blocks) if blocks else "(no documents in context)"


def fallback_answer_without_llm(query: str, selected_context: list[dict[str, Any]]) -> str:
    """Deterministic answer when LLM is off or failed: list excerpts from retrieval."""
    if not selected_context:
        return (
            "[Open query] No documents were retrieved for this question. "
            "Try Hybrid mode, rephrase, or use a demo preset."
        )
    lines = [
        "[Open query] Below are excerpts from the retrieved context "
        "(canonical demo claims are not used for this question).",
        "",
        f"**Question:** {query.strip()}",
        "",
        "**Retrieved excerpts:**",
    ]
    for item in selected_context[:8]:
        did = item.get("doc_id") or item.get("chunk_id", "—")
        ex = _excerpt_from_item(item, max_len=400)
        lines.append(f"- **{did}:** {ex or '—'}")
    lines.extend(
        [
            "",
            "_Tip: set `OPEN_QUERY_LLM_ENABLED=true` and run LM Studio for a short synthesized answer._",
        ]
    )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# LM Studio / OpenAI-compatible chat
# ---------------------------------------------------------------------------


_SYSTEM_PROMPT = """You are a careful assistant for an internal engineering corpus (ADRs, incidents, policies).
Answer ONLY using the provided context blocks. Each block starts with a document id like [ADR-001].
If the context does not contain enough information, say what is missing and which doc ids you used.
Keep the answer concise (2–6 sentences). Do not invent document ids or facts not supported by the context."""


def generate_answer_from_context_llm(
    query: str,
    selected_context: list[dict[str, Any]],
) -> str | None:
    """Call local chat completions API. Returns None on skip, failure, or empty context."""
    if not open_query_llm_enabled():
        return None
    if not selected_context:
        return None

    base, model, api_key = _lm_config()
    url = f"{base}/chat/completions"
    ctx = pack_context_for_prompt(selected_context)
    user_msg = f"Context:\n{ctx}\n\nQuestion:\n{query.strip()}"

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
        "temperature": LLM_TEMPERATURE,
        "seed": LLM_SEED,
        "max_tokens": 900,
    }

    headers = {"Content-Type": "application/json"}
    if api_key and api_key != "not-needed":
        headers["Authorization"] = f"Bearer {api_key}"

    tracer = get_tracer()
    # OpenInference LLM span — Phoenix Metrics tab aggregates token usage,
    # latency and error rate from spans with kind="LLM" and the attributes below.
    with tracer.start_as_current_span(
        "llm_call",
        attributes={
            "openinference.span.kind": "LLM",
            "llm.model_name": model,
            "llm.invocation_parameters": json.dumps(
                {"temperature": LLM_TEMPERATURE, "seed": LLM_SEED, "max_tokens": 900}
            ),
            "input.value": user_msg[:2000],
            "input.mime_type": "text/plain",
        },
    ) as llm_span:
        try:
            with httpx.Client(timeout=_timeout_seconds()) as client:
                r = client.post(url, headers=headers, json=payload)
                r.raise_for_status()
                data = r.json()
        except (httpx.HTTPError, json.JSONDecodeError, KeyError, TypeError):
            return None

        try:
            choice = data["choices"][0]
            msg = choice.get("message") or {}
            content = (msg.get("content") or "").strip()
            usage = data.get("usage") or {}
            prompt_tokens: int = usage.get("prompt_tokens", 0)
            completion_tokens: int = usage.get("completion_tokens", 0)
        except (IndexError, KeyError, TypeError):
            return None

        if not content:
            return None

        llm_span.set_attribute("output.value", content[:2000])
        llm_span.set_attribute("output.mime_type", "text/plain")
        if prompt_tokens:
            llm_span.set_attribute("llm.token_count.prompt", prompt_tokens)
        if completion_tokens:
            llm_span.set_attribute("llm.token_count.completion", completion_tokens)
        if prompt_tokens or completion_tokens:
            llm_span.set_attribute(
                "llm.token_count.total", prompt_tokens + completion_tokens
            )

    return (
        f"{content}\n\n"
        "— _Answer synthesized from retrieved context (open query; not using the "
        "three fixed demo claim bundles)._"
    )


# ---------------------------------------------------------------------------
# Evidence links for OPEN-01 (all context docs as supporting chunks)
# ---------------------------------------------------------------------------

OPEN_CLAIM_ID = "OPEN-01"


def build_open_query_claim_and_evidence(
    selected_context: list[dict[str, Any]],
) -> tuple[dict, list[dict]]:
    """One partial_support claim + chunk evidence for each context item (cap 8)."""
    evidence_ids: list[str] = []
    evidence_links: list[dict] = []

    claim = {
        "claim_id": OPEN_CLAIM_ID,
        "claim_text": (
            "Answer for this question is derived from the retrieved context "
            "(non-canonical query — no fixed demo claim set)."
        ),
        "support_strength": "partial_support",
        "evidence_ids": evidence_ids,
    }

    seen_docs: set[str] = set()
    for item in selected_context[:8]:
        doc_id = item.get("doc_id") or ""
        if not doc_id:
            # vector-only chunk row
            cid = item.get("chunk_id", "")
            if not cid:
                continue
            ev_id = f"ev:{OPEN_CLAIM_ID}:{cid}"
        else:
            if doc_id in seen_docs:
                continue
            seen_docs.add(doc_id)
            ev_id = f"ev:{OPEN_CLAIM_ID}:{doc_id}"

        evidence_ids.append(ev_id)
        chunks = item.get("chunks", [])
        text_excerpt = ""
        if chunks and isinstance(chunks[0], dict):
            raw = chunks[0].get("text", "")
            text_excerpt = raw[:300] + "…" if len(raw) > 300 else raw
        elif item.get("text"):
            raw = item["text"]
            text_excerpt = raw[:300] + "…" if len(raw) > 300 else raw

        entry: dict[str, Any] = {
            "evidence_id": ev_id,
            "claim_id": OPEN_CLAIM_ID,
            "doc_id": doc_id or None,
            "doc_type": item.get("doc_type", "unknown"),
            "evidence_type": "chunk",
            "text_excerpt": text_excerpt or "—",
            "source": item.get("source", ""),
            "final_score": item.get("final_score") or item.get("score"),
        }
        if item.get("chunk_id"):
            entry["chunk_id"] = item["chunk_id"]
        evidence_links.append({k: v for k, v in entry.items() if v is not None})

    return claim, evidence_links
