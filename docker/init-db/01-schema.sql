-- ============================================================
-- Evidence-Aware Demo — database schema
-- Runs automatically on first container start via
-- docker-entrypoint-initdb.d/
-- ============================================================

-- ── Extensions ───────────────────────────────────────────────
CREATE EXTENSION IF NOT EXISTS vector;

LOAD 'age';
CREATE EXTENSION IF NOT EXISTS age;
SET search_path = ag_catalog, "$user", public;

-- ── Chunks (text segments + vector embeddings) ──────────────
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id    TEXT PRIMARY KEY,
    doc_id      TEXT NOT NULL,
    doc_type    TEXT NOT NULL,
    field_name  TEXT NOT NULL,
    text        TEXT NOT NULL,
    metadata    JSONB NOT NULL DEFAULT '{}',
    -- Populated by the vector-build step (make run-vector-index).
    -- NULL until embeddings are written.
    embedding   vector(384)
);

-- Index for ANN vector search (cosine distance).
-- IVFFlat with lists=10 is appropriate for the ~75-chunk demo corpus.
-- Must be created AFTER the table is populated (at least one row),
-- so the ingestion pipeline re-creates it if needed.
-- We leave creation of the actual index to the vector builder;
-- only the B-tree auxiliary index is created here.
CREATE INDEX IF NOT EXISTS idx_chunks_doc_id ON chunks (doc_id);

-- ── Entities ─────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS entities (
    entity_id    TEXT PRIMARY KEY,
    chunk_id     TEXT NOT NULL REFERENCES chunks(chunk_id) ON DELETE CASCADE,
    doc_id       TEXT NOT NULL,
    entity_type  TEXT NOT NULL,
    surface_form TEXT NOT NULL,
    canonical_id TEXT
);

CREATE INDEX IF NOT EXISTS idx_entities_chunk_id ON entities (chunk_id);
CREATE INDEX IF NOT EXISTS idx_entities_doc_id ON entities (doc_id);

-- ── Relations ─────────────────────────────────────────────────
-- Relations are stored in both this relational table (for SQL joins) and
-- as edges in the AGE knowledge_graph (for Cypher path traversal).
CREATE TABLE IF NOT EXISTS relations (
    relation_id   TEXT PRIMARY KEY,
    source_id     TEXT NOT NULL,
    relation_type TEXT NOT NULL,
    target_id     TEXT NOT NULL,
    source_field  TEXT NOT NULL,
    demo_role     TEXT
);

CREATE INDEX IF NOT EXISTS idx_relations_source ON relations (source_id);
CREATE INDEX IF NOT EXISTS idx_relations_target ON relations (target_id);

-- ── Provenance ────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS provenance (
    record_id           TEXT PRIMARY KEY,
    object_id           TEXT NOT NULL,
    object_type         TEXT NOT NULL,     -- document | chunk | entity | relation
    source_document_id  TEXT NOT NULL,
    extraction_activity TEXT NOT NULL,
    producing_agent     JSONB NOT NULL,
    approving_agent     JSONB,
    run_id              TEXT,
    created_at          TEXT NOT NULL,
    trust_note          TEXT
);

CREATE INDEX IF NOT EXISTS idx_provenance_object ON provenance (object_id, object_type);

-- ── Lineage ───────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS lineage (
    event_id          TEXT PRIMARY KEY,
    stage_name        TEXT NOT NULL,
    input_object_ids  TEXT[] NOT NULL DEFAULT '{}',
    output_object_ids TEXT[] NOT NULL DEFAULT '{}',
    job_id            TEXT,
    run_id            TEXT,
    created_at        TEXT NOT NULL,
    notes             TEXT
);

-- GIN index enables efficient array overlap queries (&&) used by
-- evidence/linker.py to find events touching a given doc_id set.
CREATE INDEX IF NOT EXISTS idx_lineage_input_ids  ON lineage USING GIN (input_object_ids);
CREATE INDEX IF NOT EXISTS idx_lineage_output_ids ON lineage USING GIN (output_object_ids);

-- ── Semantic model (concepts, aliases, exclusions, warnings) ──
-- Stores the concept registry so it can be edited without code changes.
-- The Python runtime layer (semantic/concepts.py) remains for backward
-- compatibility but is populated from this table via the ingestion pipeline.
CREATE TABLE IF NOT EXISTS semantic_concepts (
    concept_id   TEXT PRIMARY KEY,
    concept_type TEXT NOT NULL,
    description  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS semantic_aliases (
    concept_id  TEXT NOT NULL REFERENCES semantic_concepts(concept_id) ON DELETE CASCADE,
    alias_text  TEXT NOT NULL,
    PRIMARY KEY (concept_id, alias_text)
);

CREATE TABLE IF NOT EXISTS semantic_exclusions (
    concept_id          TEXT NOT NULL REFERENCES semantic_concepts(concept_id) ON DELETE CASCADE,
    excludes_concept_id TEXT NOT NULL,
    PRIMARY KEY (concept_id, excludes_concept_id)
);

CREATE TABLE IF NOT EXISTS semantic_doc_exclusions (
    concept_id      TEXT NOT NULL REFERENCES semantic_concepts(concept_id) ON DELETE CASCADE,
    excluded_doc_id TEXT NOT NULL,
    PRIMARY KEY (concept_id, excluded_doc_id)
);

CREATE TABLE IF NOT EXISTS semantic_warnings (
    concept_id   TEXT PRIMARY KEY REFERENCES semantic_concepts(concept_id) ON DELETE CASCADE,
    warning_text TEXT NOT NULL
);

-- ── Claims registry ───────────────────────────────────────────
CREATE TABLE IF NOT EXISTS claims (
    claim_id           TEXT PRIMARY KEY,
    query_id           TEXT NOT NULL,
    claim_text         TEXT NOT NULL,
    unsupported_reason TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS claim_evidence_rules (
    claim_id  TEXT NOT NULL REFERENCES claims(claim_id) ON DELETE CASCADE,
    rule_type TEXT NOT NULL,   -- strong | partial | contaminant
    doc_id    TEXT NOT NULL,
    PRIMARY KEY (claim_id, rule_type, doc_id)
);

CREATE TABLE IF NOT EXISTS claim_relation_evidence (
    claim_id      TEXT NOT NULL REFERENCES claims(claim_id) ON DELETE CASCADE,
    relation_type TEXT NOT NULL,
    PRIMARY KEY (claim_id, relation_type)
);

CREATE TABLE IF NOT EXISTS answer_templates (
    query_id    TEXT NOT NULL,
    profile_key TEXT NOT NULL,
    answer_text TEXT NOT NULL,
    PRIMARY KEY (query_id, profile_key)
);

-- ── AGE knowledge graph ───────────────────────────────────────
SELECT ag_catalog.create_graph('knowledge_graph');
