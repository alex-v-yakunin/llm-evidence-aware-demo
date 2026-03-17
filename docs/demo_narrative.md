# Demo Narrative

**Status:** Complete — Phase 1

---

## The Demo Thesis

Modern RAG systems fail in predictable ways that are invisible to the people relying on them.

Vector retrieval misses semantically distant but structurally connected evidence.
Graph retrieval recovers structure but cannot rank answer relevance.
Neither approach surfaces *where* the evidence came from, *how* it was produced, or *whether* the answer claim is actually supported.

This demo proves — live, with a controlled dataset — that all seven of these failures are real and
that each layer of the full system (hybrid retrieval, semantic interpretation, evidence selection,
provenance, lineage) adds visible, measurable value.

The demo is built around a fictional streaming platform called **StreamCore**. The corpus is a
small set of Architecture Decision Records (ADRs), system/component cards, incident notes,
policy documents, and committee change notes. Every document, chunk, claim, evidence item,
provenance record, and lineage event has a stable ID that appears consistently across retrieval
output, UI panels, and trace artifacts.

---

## The Seven Thesis Points

Each point is proved by a specific query in this demo. None is vague or assumed.

### Point 1 — Vector-only retrieval is not sufficient

A document that is semantically distant from the query but directly relevant to the answer
will be missed. This is not a tuning problem. It is a fundamental limitation of
embedding-similarity search when business language varies across documents.

**Demonstrated by:** Query 1. The incident note `INC-001` (JWT token invalidation) uses the words
"revocation registry", "stateless token", and "invalidation cascade" — not "JWT authentication".
Vector search on the query "JWT-based authentication risks" does not return `INC-001` in the
top-10 results. The relevant risk is invisible to vector-only retrieval.

### Point 2 — Graph-only retrieval is not sufficient

A graph traversal from a query anchor finds structurally related nodes, but cannot distinguish
which of those nodes are relevant to the *answer*. The result is a set that contains the right
evidence mixed with structural neighbors that have no answer value.

**Demonstrated by:** Query 1. Graph expansion from `ADR-001 (AuthService JWT decision)` returns
6+ nodes including `POL-001 (General Security Standards)` and `SYS-003 (Mobile API)`. The traversal
finds the correct node `INC-001` but returns it alongside material that would dilute the answer.
Without reranking, graph-only context is too broad and too noisy.

### Point 3 — Hybrid retrieval provides better candidate knowledge

Combining vector seeds with graph expansion, followed by reranking against the query, produces a
candidate set that is both broader (graph recovers what vector misses) and more focused
(reranking removes structural noise).

**Demonstrated by:** Query 1, Query 2, and Query 3. In each case, the hybrid context contains the
critical evidence item that was absent from vector-only results, while being smaller and better
ranked than the raw graph output.

### Point 4 — Semantic modeling improves interpretation quality and reduces meaning-level errors

Business language is ambiguous. Without a semantic model, "active subscriber" and "registered user"
map to different documents. "Deprecated" and "superseded" describe the same relationship using
different words. These are not spelling errors — they are genuine business meaning differences
that embedding models do not resolve.

**Demonstrated by:** Query 2 ("deprecated" vs "superseded") and Query 3 ("active subscribers" vs
"paying active subscribers" vs "monthly active users"). In both cases, the semantic model
provides an explicit alias resolution that changes which documents are retrieved, and the
difference is visible in the semantic interpretation strip.

### Point 5 — Evidence selection is required to support answer claims

Not every retrieved chunk supports a specific claim. A system that returns a context window and
generates an answer without claim-level evidence selection cannot tell you which parts of the
answer are supported and which are not.

**Demonstrated by:** All three queries. Each answer is decomposed into explicit claims. Each claim
is linked to specific evidence items. Claims that are unsupported in a given retrieval mode are
marked explicitly. In vector-only mode, `CLAIM-Q2-01` is unsupported because the supporting
document was not retrieved.

### Point 6 — Provenance must show where evidence came from

An evidence item is not just text. It has an origin: a source document, an extraction activity,
a producing agent, and a timestamp. When the approving authority for a decision is no longer
active, or when a document was produced by an automated extraction rather than a human expert,
that context changes how much weight to give the claim.

**Demonstrated by:** Query 2. `ADR-003` was approved by a Finance Committee that was later
dissolved. The provenance record carries a trust note: *"Approving authority no longer active —
historical decision authority unclear."* This information is not in the text of the ADR. It is
only visible through the provenance layer.

### Point 7 — Lineage must show how source data became answerable evidence

Evidence does not appear from nowhere. A chunk came from a document. A document was processed by
an ingestion job. A retrieval run produced a candidate set. An evidence selection step produced
a bundle. A prompt assembly step packed a context. The answer was generated from that context.
Every step in this chain is a lineage event. Without lineage, it is impossible to explain *why*
a particular claim exists in the answer, or *why* a particular document is not in the evidence.

**Demonstrated by:** Query 2. The answer to "why was the original payment approach replaced" traces
through: `answer → CLAIM-Q2-02 → evidence:INC-002 → lineage:INC-002 ingested → lineage:ADR-007
extraction → lineage:COM-001 review event → lineage:INC-002 trigger`. The Lineage panel makes
this chain walkable step by step.

---

## The Synthetic Domain: StreamCore

StreamCore is a fictional B2C subscription streaming platform. It delivers video and audio content
to paying subscribers across web, mobile, and smart TV clients.

The corpus covers a three-year window of architectural evolution: initial launch, scaling events,
two payment system revisions, an authentication consolidation, and a CDN capacity crisis.

**Why StreamCore is well-suited for this demo:**

- ADRs are natural and numerous: auth, payments, CDN, data retention, API gateway, user accounts
- Metric language varies deliberately: "active user", "paying subscriber", "registered account",
  "monthly active user", "paying active subscriber" — all appear in different documents
- Decision supersession is natural: the platform revised its payment system after an incident,
  and the original ADR is still in the corpus with different language than the revision
- Incidents link to decisions: INC-002 triggered the payment ADR revision; INC-004 triggered the
  CDN autoscaling decision — lineage is real
- Teams and committees are named: Security Committee, Finance Committee (now dissolved), Platform
  Engineering, Data Team — provenance has actors
- The corpus is small enough (30–35 documents) that every document can be understood in context
  during a live demo

---

## Audience Framing

This demo is intended for a technical conference audience — engineers, architects, and technical
leads who build or evaluate RAG systems.

The narrative is structured as a progression of failures and solutions:

1. Start with a plausible question. A real user would ask this.
2. Show what vector-only gives you. Point out what is missing.
3. Show what graph-only gives you. Point out what is noisy.
4. Show what hybrid gives you. Point out the improvement.
5. Show what the semantic model adds. Point out the meaning-level difference.
6. Show evidence selection. Point out the unsupported claim.
7. Show provenance. Point out the trust note.
8. Show lineage. Point out the source-to-answer chain.

Each step should feel like a logical extension, not a feature demo. The audience should leave
with a mental model: *every layer solves a problem that the previous layer leaves unsolved*.

---

## What This Demo Is Not

- It is not a performance benchmark.
- It is not a production system.
- It is not a general-purpose search evaluation.
- It is not a demonstration of prompt engineering quality.
- It is not a claim that this specific architecture is optimal.

It is a proof of concept that makes seven specific, testable claims about retrieval quality,
semantic modeling, evidence selection, provenance, and lineage — and backs each claim with a
concrete, observable demo step.
