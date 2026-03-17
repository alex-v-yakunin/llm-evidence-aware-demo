# Demo Script

**Status:** Complete — Phase 1

This is the live walkthrough script for the conference talk. It is written as a narrator guide —
what to say, what to click, and what the audience should notice at each step.

Estimated total demo time: **12–15 minutes** within the talk.
This assumes a fluent presenter who has run the demo at least 5 times beforehand.

---

## Pre-Demo Checklist (run before going on stage)

- [ ] Run `make reset` to restore known-good demo state
- [ ] Run `make run-demo` — backend on :8000, frontend on :5173
- [ ] Verify `curl http://localhost:8000/health` returns `{"status": "ok"}`
- [ ] Open browser at `http://localhost:5173`
- [ ] Open the Answer/Trace tab to confirm the UI is responsive
- [ ] Set mode to `Vector Only`
- [ ] Clear any previous query results (press Reset in query bar)
- [ ] Have fallback screenshots ready (in `/artifacts/screenshots/`)
- [ ] LM Studio: confirm local model is loaded and server is running on :1234
- [ ] Phoenix: optional — confirm `http://localhost:6006` is accessible if you plan to show it

---

## Opening (2 minutes)

**Slide or spoken:**

> "I want to show you something that most RAG demos skip. Not just that retrieval works — but
> exactly where and why it fails, what each layer adds, and how you can make every answer
> traceable back to its source."

**State the seven thesis points clearly** (these should be visible as a slide or in the talk notes):

1. Vector-only retrieval is not sufficient.
2. Graph-only retrieval is not sufficient.
3. Hybrid retrieval provides better candidate knowledge.
4. Semantic modeling reduces meaning-level errors.
5. Evidence selection is required to support answer claims.
6. Provenance must show where evidence came from.
7. Lineage must show how source data became answerable evidence.

> "I'm going to prove all seven of these — live, with a controlled dataset — using a system
> built around an architecture decision record corpus for a fictional streaming platform called
> StreamCore. Every document in this corpus has a known role. Every failure case is intentional.
> Every recovery is real."

---

## Act 1 — Query 1: Vector Failure and Hybrid Recovery (4 minutes)

### Step 1 — Set up

- Mode selector: **Vector Only**
- Query bar: click **Presets → Query 1**
- Query text: *"Which services are affected by the decision to use JWT-based authentication, and are there any known risks?"*

> "We're going to ask about JWT authentication — which services are affected, and whether there
> are known risks. Simple, plausible question."

### Step 2 — Run in Vector Only mode

- Click **Run**
- Navigate to **Retrieval** tab

> "Look at the top results. ADR-001, AuthService, API Gateway security ADR — all reasonable
> hits. But scroll down. Do you see INC-001? No. The incident note about JWT token invalidation
> is not here. It ranks outside the top 10."
>
> "Here's why: that incident note uses the words 'revocation registry', 'stateless token',
> 'invalidation cascade'. It never says 'JWT authentication'. Embedding similarity gives it a
> low score against this query. The risk is invisible."

- Navigate to **Evidence** tab
- Point to `CLAIM-Q1-02` — it should show as **Unsupported**

> "This is the evidence panel. The claim about token invalidation risk is marked Unsupported.
> Not because the risk doesn't exist — the incident is in the corpus. Because vector retrieval
> didn't find it."

### Step 3 — Switch to Graph Only

- Mode selector: **Graph Only**
- Click **Run**
- Navigate to **Retrieval** tab

> "Now let's try graph-only. The graph traversal from ADR-001 does find INC-001 — it's one hop
> away via a 'mentions' edge. But look at everything else it brought back."

- Point to the full node list: POL-001, SYS-003, SYS-004, SYS-002

> "Eight nodes. Three of them — the general security policy, the UserService card, the Mobile
> API card — have essentially no answer relevance to the specific risk question. Graph retrieval
> found the right item, but buried it in noise."

### Step 4 — Switch to Hybrid

- Mode selector: **Hybrid**
- Click **Run**
- Navigate to **Retrieval** tab

> "Hybrid mode: vector seeds, then graph expansion, then reranking. Five items. INC-001 is
> number two. The noise is gone."

- Navigate to **Corpus** tab, select **Embedding Map**

> "Look at the embedding map. INC-001 is over here — far from the JWT cluster in embedding
> space. Vector search couldn't reach it. But the graph edge made it findable. Hybrid
> brought it in and the reranker promoted it."

- Navigate to **Evidence** tab

> "`CLAIM-Q1-02` is now Strong Support. Same query. Same corpus. Different retrieval mode."

### Step 5 — Quick panel walk (while in Hybrid mode)

- **Corpus → Graph Map**: show ADR-001 → INC-001 edge highlighted as the recovery path
- **Provenance panel**: show ADR-001 provenance — approved by Security Committee, 2022-03-15

> "Every item in the evidence set has a provenance record. We know when it was created, who
> approved it, and how it was extracted. That's points 1, 2, 3, and part of 6 demonstrated."

---

## Act 2 — Query 2: Superseded Decision, Provenance Trust, and Lineage (5 minutes)

### Step 6 — Set up

- Mode selector: **Vector Only**
- Query bar: click **Presets → Query 2**
- Query text: *"Why was the original approach to payment processing replaced, and what justified the newer design?"*

> "Second query. We want to understand why the payment system was redesigned. This should pull
> up the original ADR and the reasoning for the change."

### Step 7 — Run in Vector Only

- Click **Run**
- Navigate to **Retrieval** tab

> "ADR-007 — the current payment ADR — is the top hit. Good. But ADR-003 — the original
> payment ADR — is not here. Why?"
>
> "Because ADR-003 was written before the platform had standardized its language. It describes
> the 'prior approach' using a 'point-to-point integration' with a 'legacy design'. It never
> uses the word 'replaced', never uses 'deprecated'. The embedding model doesn't know that
> 'legacy design replaced' means the same thing as 'superseded'."

- Navigate to **Evidence** tab
- Point to `CLAIM-Q2-01` — Unsupported

> "The claim about what the original approach was — synchronous API calls, no circuit breaker —
> is unsupported. We can't answer the question properly without ADR-003."

### Step 8 — Switch to Hybrid with Semantic Model

- Mode selector: **Hybrid + Semantic Model**
- Click **Run**
- Navigate to **Semantic Interpretation** tab

> "Now let's see what the semantic model adds. Look at the interpretation strip."

- Point to the resolved alias: `replaced → supersedes_relation`
- Point to the warning: `"deprecated" and "superseded" are synonymous in this corpus`

> "The semantic model resolved 'replaced' to the canonical concept `supersedes_relation`. It
> also emitted a proactive warning: 'deprecated and superseded are used interchangeably in this
> corpus.' That warning tells us something real about the data — and it changes what we search for."

- Navigate to **Retrieval** tab

> "Now ADR-003 is here — ranked second. Recovered via the supersedes edge, and now also
> findable via vector because the semantic interpretation seeded the right concept."

- Navigate to **Evidence** tab

> "`CLAIM-Q2-01` is now Strong Support. We can answer the original question fully."

### Step 9 — Provenance walk

- Navigate to **Provenance / Lineage** tab
- Click on ADR-003 provenance record

> "But here's something else. Look at the provenance record for ADR-003."

- Point to the trust note: `"Approving authority (Finance Committee) dissolved 2023-06-01. Historical decision — authority no longer active."`

> "ADR-003 was approved by a Finance Committee that no longer exists. That's a provenance fact —
> it's not in the text of the ADR. It changes how much weight you'd give this historical rationale
> if you were making a new decision today. Provenance is not just metadata. It's epistemic context."

### Step 10 — Lineage walk

- Stay on **Provenance / Lineage** tab
- Switch to Lineage view
- Show the Q2 answer-to-source lineage chain

> "And here's lineage. The answer to 'why was it replaced' traces back through:
> the claim, to the incident note INC-002 about payment failures and duplicate charges,
> to the emergency committee meeting COM-001 that reviewed the incidents,
> to ADR-007 that was produced from that meeting.
> Every step is a lineage event. The answer didn't come from nowhere."

> "That's points 5, 6, and 7 demonstrated — evidence selection, provenance, lineage."

---

## Act 3 — Query 3: Metric Ambiguity and the Semantic Model (3 minutes)

### Step 11 — Set up

- Mode selector: **Vector Only**
- Query bar: click **Presets → Query 3**
- Query text: *"How does the platform's content delivery infrastructure scale to handle peak subscriber load?"*

> "Last query. CDN scaling. Straightforward infrastructure question."

### Step 12 — Run in Vector Only

- Click **Run**
- Navigate to **Retrieval** tab

> "Top result: ADR-005. User Account Management. Not CDN. Why?"
>
> "ADR-005 uses the phrase 'active users' eight times. Our query uses 'subscriber load'.
> In embedding space, 'active users' and 'subscriber load' are close neighbors. The model
> doesn't know that we mean *paying subscribers*, not *registered users*. ADR-005 is a false
> positive — it's answering the wrong question."

- Navigate to **Evidence** tab
- Point to `CLAIM-Q3-01` — Unsupported or misstated

> "The key claim — that CDN autoscales based on *paying* active subscriber count, not
> registered user count — is either unsupported or wrong in this context."

### Step 13 — Switch to Hybrid + Semantic Model

- Mode selector: **Hybrid + Semantic Model**
- Click **Run**
- Navigate to **Semantic Interpretation** tab

> "Look at the semantic strip for this query."

- Point to: `active subscribers → paying_active_subscribers`
- Point to the amber warning: `"active subscribers ≠ registered_users or monthly_active_users. ADR-005 has been down-weighted."`

> "The semantic model caught the ambiguity. It resolved 'active subscribers' to the canonical
> metric `paying_active_subscribers`. It issued a warning. And it explicitly excluded ADR-005
> from the final context because it belongs to the registered-user domain, not the paying-subscriber domain."

- Navigate to **Retrieval** tab

> "ADR-011 — the CDN autoscaling ADR — is now the top result. ADR-005 is in the excluded list."

- Navigate to **Corpus** tab, select **Embedding Map**

> "On the embedding map, look at these two points — ADR-005 and ADR-011. They're close in
> embedding space. Both use 'user' and 'active' language. Vector search can't separate them.
> Only the semantic model can — because it has an explicit concept definition that says
> 'paying_active_subscribers is not the same as registered_users'."

- Navigate to **Evidence** tab

> "`CLAIM-Q3-01` is now Strong Support. The metric is correctly framed."

### Step 14 — Closing

> "Seven claims. Seven proof points. All demonstrated with the same corpus, the same queries,
> across four retrieval modes."

- (Optional) Navigate to **Answer / Trace** tab for Q3 in hybrid+semantic mode

> "And the trace shows every step — what was interpreted, what was retrieved, what was
> selected as evidence, what was excluded, and why. Every answer in this system is explainable."

---

## Fallback Plan

If the live system fails during the demo, use the pre-captured screenshots and trace artifacts
in `/artifacts/screenshots/`. The fallback sequence:

1. Show screenshot: `artifacts/screenshots/q1-vector-retrieval.png` — missing INC-001
2. Show screenshot: `artifacts/screenshots/q1-hybrid-retrieval.png` — INC-001 recovered
3. Show screenshot: `artifacts/screenshots/q2-semantic-strip.png` — alias resolution
4. Show screenshot: `artifacts/screenshots/q2-provenance-trust-note.png` — dissolved committee
5. Show screenshot: `artifacts/screenshots/q2-lineage-chain.png` — INC-002 → COM-001 → ADR-007
6. Show screenshot: `artifacts/screenshots/q3-vector-wrong.png` — ADR-005 false positive
7. Show screenshot: `artifacts/screenshots/q3-semantic-correct.png` — ADR-011 promoted

> "Even if the live run fails, the screenshots show exactly what the system does."

---

## Timing Guide

| Act | Steps | Estimated time |
|-----|-------|---------------|
| Opening | — | 2 min |
| Act 1: Q1 | Steps 1–5 | 4 min |
| Act 2: Q2 | Steps 6–10 | 5 min |
| Act 3: Q3 | Steps 11–14 | 3 min |
| **Total** | | **14 min** |

Adjust by skipping the graph map in Step 5 (saves 30s) or condensing the lineage walk in
Step 10 to a single screenshot (saves 1 min).

---

## Speaker Notes Index

| Step | Key phrase | What to emphasize |
|------|-----------|-------------------|
| 2 | "The risk is invisible" | INC-001 absence; vector's fundamental limitation |
| 3 | "Found it, but buried in noise" | Graph over-fetch; reranking necessity |
| 4 | "Five items. INC-001 is number two." | Hybrid compactness and quality |
| 7 | "Never uses the word 'replaced'" | Vocabulary mismatch; why semantic aliases matter |
| 8 | "That warning tells us something real about the data" | Semantic model as data quality insight |
| 9 | "Provenance is not just metadata. It's epistemic context." | The trust note payoff |
| 10 | "The answer didn't come from nowhere." | Lineage as accountability |
| 13 | "Only the semantic model can" | The clearest semantic model value statement |
