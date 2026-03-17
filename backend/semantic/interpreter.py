"""Semantic interpreter — maps raw query strings to SemanticInterpretation objects.

The interpreter is fully deterministic: no ML inference, no external calls.
It performs substring-based alias matching against the concept registry,
collects resolved aliases and warnings, and unions excluded_doc_ids.

This design makes the demo behaviour stable and reproducible for conference
presentations — the same query always produces the same interpretation.
"""

from __future__ import annotations

from semantic.concepts import ALL_CONCEPTS, WARNING_RULES
from models.semantic import CanonicalConcept, SemanticInterpretation


def interpret(query: str) -> SemanticInterpretation:
    """Interpret a raw query string against the concept registry.

    Algorithm:
      1. Normalize query to lowercase and strip leading/trailing whitespace.
      2. For each concept in ALL_CONCEPTS (ordered), check every alias as a
         case-insensitive substring of the normalized query.
      3. For each matched concept, record: the matching alias → concept_id
         mapping in resolved_aliases, add a warning if WARNING_RULES[concept_id]
         exists, and collect excluded_doc_ids.
      4. Deduplicate: each concept_id appears at most once in canonical_concepts;
         each alias appears at most once in resolved_aliases.
      5. Build interpretation_notes summarising the key decisions.
      6. Return SemanticInterpretation.

    Returns a SemanticInterpretation with empty lists/dicts when no aliases match.
    """
    normalized = query.lower().strip()

    matched_concepts: list[CanonicalConcept] = []
    resolved_aliases: dict[str, str] = {}
    semantic_warnings: list[str] = []
    excluded_doc_ids_set: set[str] = set()
    seen_concept_ids: set[str] = set()

    for concept in ALL_CONCEPTS:
        if concept.concept_id in seen_concept_ids:
            continue

        matched_aliases: list[str] = []
        for alias in concept.aliases:
            if alias in normalized and alias not in resolved_aliases:
                matched_aliases.append(alias)
                resolved_aliases[alias] = concept.concept_id

        if not matched_aliases:
            continue

        seen_concept_ids.add(concept.concept_id)
        matched_concepts.append(concept)

        # Emit warning if this concept has one registered
        warning = WARNING_RULES.get(concept.concept_id)
        if warning and warning not in semantic_warnings:
            semantic_warnings.append(warning)

        # Accumulate excluded doc IDs
        for doc_id in concept.excluded_doc_ids:
            excluded_doc_ids_set.add(doc_id)

    excluded_doc_ids = sorted(excluded_doc_ids_set)
    interpretation_notes = _build_notes(matched_concepts, excluded_doc_ids)

    return SemanticInterpretation(
        raw_query=query,
        canonical_concepts=matched_concepts,
        resolved_aliases=resolved_aliases,
        semantic_warnings=semantic_warnings,
        excluded_doc_ids=excluded_doc_ids,
        interpretation_notes=interpretation_notes if matched_concepts else None,
    )


def _build_notes(
    matched_concepts: list[CanonicalConcept],
    excluded_doc_ids: list[str],
) -> str:
    """Construct a human-readable summary of interpretation decisions."""
    if not matched_concepts:
        return "No canonical concepts matched. Query interpreted literally."

    concept_ids = [c.concept_id for c in matched_concepts]
    lines: list[str] = [
        f"Resolved {len(matched_concepts)} canonical concept(s): "
        + ", ".join(concept_ids)
        + "."
    ]

    if excluded_doc_ids:
        lines.append(
            f"Documents excluded from context due to domain specificity: "
            + ", ".join(excluded_doc_ids)
            + "."
        )

    # Add demo-specific notes for the key concept pairs
    if "supersedes_relation" in concept_ids:
        lines.append(
            "ADR-007 supersedes ADR-003; both are relevant to this query. "
            "ADR-003 identified as SupersededDecision matching 'original approach'."
        )
    if "paying_active_subscribers" in concept_ids:
        lines.append(
            "Semantic resolution: 'active subscribers' → paying_active_subscribers. "
            "ADR-011 uses this exact term; ADR-005 uses registered_users/monthly_active_users "
            "and has been excluded."
        )
    if "StatelessAuthToken" in concept_ids:
        lines.append(
            "StatelessAuthToken also matches 'bearer token', 'stateless token' in corpus. "
            "INC-001 uses 'stateless token' and 'token registry' — richer vector coverage in semantic mode."
        )

    return " ".join(lines)
