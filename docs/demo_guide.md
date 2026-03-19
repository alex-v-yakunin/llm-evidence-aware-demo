# Step-by-step demo guide

This guide walks you through the **LLM Evidence-Aware Demo** UI: what to click, what each tab shows, and what to look for—with **examples** tied to the three preset queries. Screenshots live in [`demo_screenshots/`](./demo_screenshots/); filenames match [`demo_screenshots/README.md`](./demo_screenshots/README.md).

**Estimated time:** 12–15 minutes for a full pass, or pick individual “cases” below.

---

## Before you start

1. **Run the stack** (from the repo root), e.g. `make run-demo` or start backend on `:8000` and frontend on `:5173`.
2. Open **`http://localhost:5173`** in a browser.
3. Optional: switch **EN / RU** and **Light / Dark** in the header—behavior is the same; only labels change.
4. You will use **Presets → Query 1 / 2 / 3** so the exact text matches the demo dataset.

---

## UI map (30 seconds)

| Area | What it does |
|------|----------------|
| **Mode** | `Vector Only` · `Graph Only` · `Hybrid` · `Hybrid + Semantic Model` — same query, different retrieval pipeline. |
| **Query bar** | Type or use **Presets**, then **Run** (or **Выполнить** in RU). One run refreshes all tabs. |
| **Header badges** | **Trace** (short id), **Mode** (current run). |
| **Tabs** | **Semantic** · **Retrieval** · **Corpus** · **Evidence** · **Provenance / Lineage** · **Answer / Trace** |

**Example:** After **Run**, open **Retrieval** first to see *candidates* vs *final context* vs *excluded*—that’s the heart of the “vector miss / hybrid recovery” story.

---

## The three preset queries (quick reference)

| Preset | Question (summary) | Main story |
|--------|--------------------|------------|
| **Query 1** | JWT auth: which services, any risks? | Vector misses **INC-001** (wording); graph is noisy; hybrid recovers **INC-001**; **CLAIM-Q1-02** flips Unsupported → Strong. |
| **Query 2** | Why was payment processing “replaced”? | Vector misses **ADR-003**; **Hybrid + Semantic** resolves *replaced* → supersedes; provenance **trust note** on ADR-003; lineage chain to sources. |
| **Query 3** | CDN scaling for peak **subscriber** load? | **ADR-005** is a false positive (wrong metric); semantic model targets *paying* subscribers; **ADR-005** may appear under **Excluded / Missed** in hybrid+semantic. |

---

## Reference format: mode → question → expected results → explanation

| Column | Meaning |
|--------|---------|
| **Mode** | Retrieval mode in the UI: Vector Only, Graph Only, Hybrid, Hybrid + Semantic Model. |
| **Question** | Full preset question text (Query 1 / 2 / 3)—use **Presets** so it matches the dataset. |
| **Expected results** | Observable UI state after **Run** (tabs: Retrieval, Evidence, Semantic, etc.). |
| **Explanation** | Why the pipeline produced that outcome (vocabulary, graph structure, reranking, semantic rules). |

Use this layout when rehearsing or writing your own notes. **Expected results** may vary slightly by build for counts/scores, but **document IDs** and **claim IDs** should match [`demo_queries.md`](./demo_queries.md).

### Query 1 (full question text)

> *Which services are affected by the decision to use JWT-based authentication, and are there any known risks?*

| Mode | Question | Expected results | Explanation |
|------|----------|------------------|-------------|
| **Vector Only** | Query 1 (above) | **Selected Context**: strong hits (**ADR-001**, **SYS-001**, etc.). **No INC-001** in context. **Evidence**: **CLAIM-Q1-02** **Unsupported** (or missing evidence for INC-001). **Embedding map**: **INC-001** visible but **not** gold-ringed as selected. | **INC-001** describes the risk with wording like “stateless token” / “revocation registry”, not “JWT”—embedding similarity stays low vs the query, so the incident is **missed** despite being relevant. |
| **Graph Only** | Query 1 | **Retrieved / Selected**: **6+** items including **INC-001**, but also **POL-001**, **SYS-002**, and other neighbors—**noise**. **Graph map**: many highlighted nodes. | Traversal from the anchor (e.g. **ADR-001**) follows **structural** edges; it **recovers INC-001** but does not rank by **answer relevance**, so irrelevant cards appear. |
| **Hybrid** | Query 1 | **Selected Context**: ~**5** compact items; **INC-001** present, often **`graph_recovery`** (or equivalent) source. **Evidence**: **CLAIM-Q1-02** **Strong** with **INC-001** chunk. **Graph map**: **ADR-001 → INC-001** visible as recovery path. | **Vector** provides seeds; **graph** adds **INC-001**; **reranking** drops low-value neighbors—**recovery without drowning in noise**. |
| **Hybrid + Semantic Model** | Query 1 | Similar to **Hybrid**, often **INC-001** also easier to reach via **enriched** vector seeds (e.g. JWT → canonical token concept). **Semantic** tab: concepts/aliases for auth/risk. | **Semantic interpretation** normalizes terms so vector search aligns with corpus vocabulary; **same narrative** as hybrid with **stronger** or earlier INC-001 surfacing. |

### Query 2 (full question text)

> *Why was the original approach to payment processing replaced, and what justified the newer design?*

| Mode | Question | Expected results | Explanation |
|------|----------|------------------|-------------|
| **Vector Only** | Query 2 (above) | Top hit **ADR-007** (current payment ADR). **ADR-003** (older rationale) often **missing** from context. **Evidence**: **CLAIM-Q2-01** (original approach) **Unsupported**. | **ADR-003** uses legacy wording (“point-to-point”, “legacy design”) and avoids “replaced/superseded”—**embedding** does not bridge to “replaced” in the question. |
| **Graph Only** | Query 2 | May pull a **wide** set of payment-related nodes; quality depends on graph seed—use for contrast if needed. | Structure-first; useful to show **over-fetch** or path diversity; main demo punch is **semantic + hybrid** for ADR-003. |
| **Hybrid** | Query 2 | **ADR-003** may appear via **supersedes** / related edges when seeds are good; context tighter than graph-only. | Combines vector + graph + rerank; **without** semantic layer, recovery of **ADR-003** can still be weaker than **Hybrid + Semantic**. |
| **Hybrid + Semantic Model** | Query 2 | **Semantic**: alias e.g. **replaced → supersedes_relation**; warnings about **deprecated/superseded** synonyms. **Retrieval**: **ADR-003** in context (often high rank). **Evidence**: **CLAIM-Q2-01** **Strong**. **Provenance**: **ADR-003** **trust note** (dissolved committee). **Lineage**: chain to **INC-002**, **COM-001**, **ADR-007**. | The **semantic model** maps user language to **canonical relations**; retrieval and evidence align with **supersedes** narrative; **provenance/lineage** show **trust** and **pipeline** beyond plain text match. |

### Query 3 (full question text)

> *How does the platform's content delivery infrastructure scale to handle peak subscriber load?*

| Mode | Question | Expected results | Explanation |
|------|----------|------------------|-------------|
| **Vector Only** | Query 3 (above) | **ADR-005** (user accounts / “active users”) often **ranks high**—**false positive** for “CDN + paying subscribers”. **Evidence**: subscriber/CDN claim **weak or Unsupported**. | Embeddings conflate **subscriber load** with **active users** language repeated in **ADR-005**; wrong document type for the **infrastructure** question. |
| **Graph Only** | Query 3 | Broad graph neighborhood; use to show **structural** spread vs **semantic** precision if you run it. | Same structural limitation as Q1 graph: **relevance** is not the primary objective. |
| **Hybrid** | Query 3 | Better than vector-only if seeds improve, but may still admit **ADR-005** without semantic gating. | Reranking helps, but **metric ambiguity** (registered vs paying) is a **meaning** problem—needs **semantic** disambiguation. |
| **Hybrid + Semantic Model** | Query 3 | **Semantic**: concepts for **paying / active subscribers**, CDN/infrastructure. **Retrieval**: **ADR-011** (or CDN-relevant docs) in context; **ADR-005** may appear under **Excluded / Missed** with **`semantic_exclusion`**. **Answer / Trace**: **semantic_interpretation** span present. | Model **excludes** docs that match the wrong **business metric**; aligns retrieval with **paying subscriber** semantics and CDN scaling evidence. |

### Cross-cutting UI checks (any mode after a successful Run)

| Mode | Question | Expected results | Explanation |
|------|----------|------------------|-------------|
| *(after Run)* | *(preset used)* | **Evidence** tab: claims with **Strong / Partial / Weak / Unsupported**; chunks, **relation** rows, or **Evidence not retrieved**. | Makes **claim ↔ evidence** explicit; mode changes which docs exist in context, so the **same claim** can flip between supported and unsupported. |
| **Hybrid** or **Hybrid + Semantic** (Q2) | Query 2 | **Provenance / Lineage**: **ADR-003** trust note; lineage stages with input/output IDs. | **Provenance** = who/when/trust; **lineage** = how raw artifacts became retrievable evidence—**governance** story. |
| **Hybrid + Semantic** (Q3) | Query 3 | **Answer / Trace**: full **Execution Trace** (**vector_search**, **semantic_interpretation**, **graph_expansion**, **reranking**, **evidence_selection**). | **Observability**: proves the pipeline ran and shows **where** semantic logic entered the path. |

---

## Part A — Query 1: Vector miss, graph noise, hybrid recovery

### A1. Vector-only miss

| Mode | Question | Expected results | Explanation |
|------|----------|------------------|-------------|
| **Vector Only** | [Query 1](#query-1-full-question-text) | **INC-001** ∉ selected context; **CLAIM-Q1-02** unsupported; UMAP: **INC-001** not gold-highlighted | Wording mismatch: incident uses non-JWT vocabulary, so **similarity ranking** drops it. |

**Goal:** Show that embedding search can miss a document that is relevant but uses different vocabulary (**INC-001** mentions “revocation registry”, “stateless token”, not “JWT”).

1. Set mode **Vector Only**.
2. **Presets → Query 1**, then **Run**.
3. Open **Retrieval**:
   - In **Selected Context**, confirm **INC-001** is **not** listed (you should still see strong JWT-related docs like **ADR-001**, **SYS-001**, etc.).
4. Open **Corpus → Embedding Map (UMAP)**:
   - Find **INC-001** (often a distinct marker, e.g. diamond for demo role *missed_relevant*): it may sit **away** from the JWT cluster.
   - Without **INC-001** in context, it should **not** have the gold “selected context” ring.
5. Open **Evidence**:
   - Find **CLAIM-Q1-02** (risk tied to **INC-001**): status **Unsupported** or “evidence not retrieved”.

**Screenshot reference:** `demo_screenshots/01-vector-miss-retrieval.png`, `01-vector-miss-embedding-map.png`, `01-vector-miss-evidence.png`

![Vector miss — Retrieval](./demo_screenshots/01-vector-miss-retrieval.png)

![Vector miss — Embedding map](./demo_screenshots/01-vector-miss-embedding-map.png)

![Vector miss — Evidence](./demo_screenshots/01-vector-miss-evidence.png)

---

### A2. Graph-only insufficiency

| Mode | Question | Expected results | Explanation |
|------|----------|------------------|-------------|
| **Graph Only** | [Query 1](#query-1-full-question-text) | **INC-001** present but among **6+** selected/retrieved items; weak neighbors (**POL-001**, **SYS-002**, …); graph map crowded | **Edges are not claims**—traversal is **structure-complete**, not **answer-optimal**. |

**Goal:** Graph finds **INC-001**, but also pulls many neighbors—**noise** dilutes the answer context.

1. Set mode **Graph Only**, **Run** (Query 1 unchanged).
2. **Retrieval**: many items in **Retrieved** / **Selected** (often 6+), including **INC-001** but also weakly relevant docs (e.g. **POL-001**, **SYS-002**).
3. **Corpus → Graph Map**: multiple nodes highlighted; hover shows labels (and optional demo roles like *graph noise*).

**Screenshot reference:** `02-graph-only-retrieval.png`, `02-graph-only-graph-map.png`

![Graph only — Retrieval](./demo_screenshots/02-graph-only-retrieval.png)

![Graph only — Graph map](./demo_screenshots/02-graph-only-graph-map.png)

---

### A3. Hybrid recovery

| Mode | Question | Expected results | Explanation |
|------|----------|------------------|-------------|
| **Hybrid** | [Query 1](#query-1-full-question-text) | ~5 items in context; **INC-001** with graph-recovery signal; **CLAIM-Q1-02** strong; graph: **ADR-001 → INC-001** | **Seeds + expansion + rerank** recover the doc and **strip noise**—same query, better **evidence closure**. |

**Goal:** Same query; **Hybrid** combines vector seeds + graph expansion + reranking → compact context with **INC-001** and strong evidence for the risk claim.

1. Set mode **Hybrid**, **Run**.
2. **Retrieval**:
   - **INC-001** appears in **Selected Context**, often with **`graph_recovery`** (or similar) as source—meaning graph path, not pure vector.
   - Context is **smaller** than graph-only; irrelevant nodes dropped by reranking.
3. **Corpus → Graph Map**: highlight path **ADR-001 → INC-001** (recovery edge).
4. **Evidence**: **CLAIM-Q1-02** becomes **Strong** (or fully supported with **INC-001** chunk).

**Screenshot reference:** `03-hybrid-retrieval.png`, `03-hybrid-graph-map.png`

![Hybrid — Retrieval](./demo_screenshots/03-hybrid-retrieval.png)

![Hybrid — Graph map](./demo_screenshots/03-hybrid-graph-map.png)

**Talking point:** *Same question, same corpus—only the retrieval mode changed; the “risk” claim becomes grounded.*

---

## Part B — Semantic layer (Query 2 or 3)

### B1. Semantic interpretation strip

| Mode | Question | Expected results | Explanation |
|------|----------|------------------|-------------|
| **Hybrid + Semantic** | [Query 2](#query-2-full-question-text) or [Query 3](#query-3-full-question-text) | **Semantic** tab: raw query, **canonical concepts**, **resolved aliases**, optional **warnings** | **Interpretation layer** runs before/at retrieval so search uses **normalized meaning**, not only raw string embeddings. |

**Goal:** Show query normalization: canonical concepts, **resolved aliases**, warnings.

1. **Presets → Query 2** (or **Query 3** for metric disambiguation).
2. Set **Hybrid + Semantic Model**, **Run**.
3. Open **Semantic Interpretation**:
   - **Raw Query** vs **Canonical Concepts**
   - **Resolved Aliases** (e.g. Query 2: *replaced* → supersedes-related concept)
   - **Semantic Warnings** if any (synonym / ambiguity notes)

**Screenshot reference:** `04-semantic-interpretation.png`

![Semantic interpretation](./demo_screenshots/04-semantic-interpretation.png)

---

### B2. Retrieval + exclusion (Query 3 example)

| Mode | Question | Expected results | Explanation |
|------|----------|------------------|-------------|
| **Hybrid + Semantic** | [Query 3](#query-3-full-question-text) | **Selected**: CDN / correct-metric docs (e.g. **ADR-011**); **Excluded / Missed**: **ADR-005**, reason **`semantic_exclusion`** (if populated for this run) | **Wrong-metric** doc is treated as **domain-mismatched** and removed from final context despite loose lexical overlap. |

**Goal:** Semantic model steers retrieval away from wrong metric/doc (e.g. **ADR-005** vs CDN/subscriber intent).

1. **Query 3**, **Hybrid + Semantic Model**, **Run**.
2. **Retrieval**:
   - **Selected Context** should favor CDN / subscriber-metric docs (e.g. **ADR-011**).
   - **Excluded / Missed** may list **ADR-005** with reason like **`semantic_exclusion`**—relevant in a loose sense but **wrong domain/metric** for the demo.

**Screenshot reference:** `04-semantic-retrieval.png`

![Semantic — Retrieval (Q3)](./demo_screenshots/04-semantic-retrieval.png)

---

## Part C — Evidence, provenance, lineage, trace

### C1. Evidence panel (claims ↔ chunks / relations)

| Mode | Question | Expected results | Explanation |
|------|----------|------------------|-------------|
| **Any** (contrast **Vector** vs **Hybrid** on **Q1**) | [Query 1](#query-1-full-question-text) | **Vector**: **CLAIM-Q1-02** unsupported. **Hybrid**: same claim **strong** with **INC-001** chunk (and/or relation) | The **claims list is stable**; **evidence links** change because **selected context** changed—**grounding** is a retrieval artifact. |

**Goal:** Each **claim** shows support strength and linked **chunk** / **relation** / **missing** evidence.

1. After any successful **Run**, open **Evidence**.
2. Walk one **Strong** claim: expand to see chunk text or relation triple.
3. Contrast with **Unsupported** or **Evidence not retrieved** (e.g. **CLAIM-Q1-02** in vector-only Q1).

**Screenshot reference:** `05-evidence-panel.png`

![Evidence panel](./demo_screenshots/05-evidence-panel.png)

---

### C2. Provenance (trust)

| Mode | Question | Expected results | Explanation |
|------|----------|------------------|-------------|
| **Hybrid** or **Hybrid + Semantic** | [Query 2](#query-2-full-question-text) | **Provenance** card for **ADR-003** with **amber trust note** (e.g. dissolved committee) | **Trust** is **metadata about the source**, not sentence-level relevance—audiences should weigh historical approvals differently. |

**Goal:** Evidence is not anonymous—**who produced/approved**, plus **trust notes**.

1. **Query 2**, **Hybrid** (or **Hybrid + Semantic**), **Run**.
2. **Provenance / Lineage → Provenance** column.
3. Find **ADR-003**: look for **amber** trust note (e.g. dissolved approving committee)—*epistemic* context, not in the ADR body.

**Screenshot reference:** `06-provenance-trust-note.png`

![Provenance trust note](./demo_screenshots/06-provenance-trust-note.png)

---

### C3. Lineage (pipeline chain)

| Mode | Question | Expected results | Explanation |
|------|----------|------------------|-------------|
| **Hybrid** or **Hybrid + Semantic** | [Query 2](#query-2-full-question-text) | **Lineage** column: ordered stages (**evidence_selection** → … → **raw_ingestion**), **in/out** object IDs, notes | Answers are **not magic**—each ID shows **which artifact fed which step** in the demo pipeline. |

**Goal:** Show how artifacts flow backward from answer/evidence toward ingestion (stages + object IDs).

1. Same tab, **Lineage** column.
2. Scroll the chain: e.g. **evidence_selection** → … → **raw_ingestion**, with **input/output** IDs and notes where present.

**Screenshot reference:** `07-lineage-chain.png`

![Lineage chain](./demo_screenshots/07-lineage-chain.png)

---

### C4. Answer + full execution trace

| Mode | Question | Expected results | Explanation |
|------|----------|------------------|-------------|
| **Hybrid + Semantic** | [Query 3](#query-3-full-question-text) | **Answer / Trace**: answer text, claims list, **Execution Trace** with **semantic_interpretation** + other spans and timings | **Trace** is the **backstage receipt**—proves semantic, graph, and rerank steps all **ran** for this query id. |

**Goal:** Final **answer text**, **claims**, and **Execution Trace** spans (timings, inputs/outputs).

1. **Query 3** + **Hybrid + Semantic** is a strong choice (shows **semantic_interpretation** span).
2. Open **Answer / Trace**:
   - Read **Answer** and **Claims**.
   - Scroll to **Execution Trace**: **vector_search**, **semantic_interpretation** (if applicable), **graph_expansion**, **reranking**, **evidence_selection**.

**Screenshot reference:** `08-full-trace.png`

![Full trace](./demo_screenshots/08-full-trace.png)

---

## Suggested demo order (one linear path)

| Step | Action | Tab / focus |
|------|--------|-------------|
| 1 | Q1, **Vector Only**, Run | **Retrieval** + **Evidence** (miss **INC-001**, unsupported Q1-02) |
| 2 | **Graph Only**, Run | **Retrieval** + **Graph Map** (noise) |
| 3 | **Hybrid**, Run | **Retrieval** + **Graph Map** + **Evidence** (recovery) |
| 4 | Q2, **Hybrid + Semantic**, Run | **Semantic** → **Retrieval** → **Evidence** |
| 5 | Same run | **Provenance / Lineage** (trust + chain) |
| 6 | Q3, **Hybrid + Semantic**, Run | **Retrieval** (excluded) + **Answer / Trace** (full spans) |

---

## Glossary (for presenters)

| Term | Meaning in this UI |
|------|---------------------|
| **Retrieved candidates** | Pool before / around reranking (vector and/or graph). |
| **Selected context** | Final top-*k* passed to evidence selection / answer. |
| **Excluded / Missed** | Relevant-ish items **not** in context (e.g. semantic exclusion, low rerank score)—mainly hybrid modes. |
| **Strong / Partial / Weak / Unsupported** | Per-claim evidence strength. |
| **Provenance** | Origin and agents for evidence objects; **trust note** flags reliability context. |
| **Lineage** | Stage-by-stage pipeline events linking outputs to inputs. |
| **Execution trace** | Instrumented steps with duration and metadata. |

---

## PDF export

A pre-built PDF may be committed as [`demo_guide.pdf`](./demo_guide.pdf). To regenerate (requires [Pandoc](https://pandoc.org/) and **XeLaTeX**, e.g. MacTeX; use a Unicode-capable font for Cyrillic in the source):

```bash
# from repository root
pandoc docs/demo_guide.md -o docs/demo_guide.pdf \
  --pdf-engine=xelatex \
  -V mainfont="Arial Unicode MS" \
  --resource-path=docs:docs/demo_screenshots
```

On Linux, set `-V mainfont="DejaVu Sans"` or another font that covers Cyrillic if the build fails on Unicode.

---

## Related docs

- Narrative script: [`demo_script.md`](./demo_script.md)
- Query specs and expected per-mode behavior: [`demo_queries.md`](./demo_queries.md)
- Pass criteria: [`success_criteria.md`](./success_criteria.md)
- Screenshot checklist: [`demo_screenshots/README.md`](./demo_screenshots/README.md)
- Russian case-by-case instructions: [`demo_cases_instruction_ru.md`](./demo_cases_instruction_ru.md)
