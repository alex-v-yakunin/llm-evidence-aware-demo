"""Semantic model — canonical concept and interpretation types.

The semantic model is a deterministic rule/lookup system (no ML inference).
It maps raw query terms to canonical concept IDs, emits resolved aliases,
and produces warnings for ambiguous business terms that differ across
document vocabulary groups.

Demo-critical contracts:
  - Q2: "replaced" → supersedes_relation (SC-S1); warning about deprecated/superseded (SC-S2)
  - Q3: "active subscribers" → paying_active_subscribers (SC-S3);
        warning about registered_users exclusion (SC-S4);
        ADR-005 excluded from retrieval context (SC-S6)
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class CanonicalConcept(BaseModel):
    """A single entry in the semantic concept registry."""

    concept_id: str = Field(
        ...,
        description=(
            "Stable concept identifier used throughout the pipeline. "
            "Examples: 'paying_active_subscribers', 'supersedes_relation', 'StatelessAuthToken'"
        ),
    )
    concept_type: str = Field(
        ...,
        description=(
            "Concept category. One of: "
            "'metric' | 'relation_type' | 'component' | 'risk' | 'process'"
        ),
    )
    description: str = Field(
        ...,
        description="Human-readable definition shown in the Semantic strip panel.",
    )
    aliases: list[str] = Field(
        default_factory=list,
        description=(
            "Lowercase raw terms that map to this concept. "
            "The interpreter checks these as substrings of the normalized query."
        ),
    )
    excludes: list[str] = Field(
        default_factory=list,
        description=(
            "Concept IDs that are mutually exclusive with this concept. "
            "Used to annotate conflicts in the semantic strip."
        ),
    )
    excluded_doc_ids: list[str] = Field(
        default_factory=list,
        description=(
            "Document IDs that should be excluded from retrieval context when this "
            "concept fires. Populated for concepts that imply domain specificity — "
            "e.g. paying_active_subscribers excludes ADR-005 (SC-S6)."
        ),
    )


class SemanticInterpretation(BaseModel):
    """The result of running the semantic interpreter over a raw query string.

    Produced by ``interpret(query)`` in ``semantic.interpreter``.
    Consumed by the orchestration layer (Phase 11) to:
      1. Enrich the vector search query with canonical concept tokens
      2. Filter out excluded documents before context packing (SC-S6)
      3. Populate the Semantic strip panel in the demo UI
    """

    raw_query: str = Field(..., description="The original unmodified query string.")
    canonical_concepts: list[CanonicalConcept] = Field(
        default_factory=list,
        description="Concepts matched in the query, in order of appearance.",
    )
    resolved_aliases: dict[str, str] = Field(
        default_factory=dict,
        description=(
            "Map from matched raw alias term to its canonical concept_id. "
            "Example: {'active subscribers': 'paying_active_subscribers', "
            "'replaced': 'supersedes_relation'}"
        ),
    )
    semantic_warnings: list[str] = Field(
        default_factory=list,
        description=(
            "Amber-badge warning strings for the Semantic strip. "
            "Emitted when a resolved concept implies exclusions or has known synonymy "
            "ambiguity in the corpus."
        ),
    )
    excluded_doc_ids: list[str] = Field(
        default_factory=list,
        description=(
            "Union of all matched concept.excluded_doc_ids. "
            "These documents are removed from the retrieval context in semantic mode (SC-S6)."
        ),
    )
    interpretation_notes: str | None = Field(
        default=None,
        description=(
            "Free-text annotation for the Semantic strip panel. "
            "Summarises the key interpretation decisions for demo narration."
        ),
    )
