"""Relation extractor — derives typed relations between documents.

Two sources are combined into a single deduplicated ``Relation`` list:

1. **YAML structured fields** (from all 33 raw documents)
   Fields that encode explicit cross-references are mapped to relation types:

   ADR fields:
     supersedes          → "supersedes"
     related_risks       → "related_to"   (ADR → INC)
     affected_systems    → "affects"      (ADR → SYS)
     approved_by         → "approved_by"  (ADR → COM)

   Incident fields:
     related_decisions   → "related_to"   (INC → ADR)
     impacted_systems    → "affects"      (INC → SYS)

   Policy fields:
     related_decisions   → "related_to"   (POL → ADR)
     affected_systems    → "constrains"   (POL → SYS)

   System fields:
     dependencies        → "depends_on"   (SYS → SYS)

   Committee fields:
     impacted_objects    → "references"   (COM → *)

2. **``dataset/generated/edges.json``** (authored edge list)
   Loaded directly and converted to ``Relation`` objects, preserving
   the ``demo_role`` field.  When an edge from the JSON duplicates a
   relation already derived from YAML fields, the JSON version wins
   (it carries ``demo_role`` metadata that YAML extraction does not have).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from models.relation import Relation
from storage.paths import DATASET_RAW_DIR, EDGES_PATH

# ---------------------------------------------------------------------------
# YAML field → relation type mapping per doc_type
# ---------------------------------------------------------------------------

# Each entry: (yaml_field_key, relation_type, is_list)
_ADR_RELATION_FIELDS: list[tuple[str, str, bool]] = [
    ("supersedes", "supersedes", False),
    ("related_risks", "related_to", True),
    ("affected_systems", "affects", True),
    ("approved_by", "approved_by", False),
]

_INCIDENT_RELATION_FIELDS: list[tuple[str, str, bool]] = [
    ("related_decisions", "related_to", True),
    ("impacted_systems", "affects", True),
]

_POLICY_RELATION_FIELDS: list[tuple[str, str, bool]] = [
    ("related_decisions", "related_to", True),
    ("affected_systems", "constrains", True),
]

_SYSTEM_RELATION_FIELDS: list[tuple[str, str, bool]] = [
    ("dependencies", "depends_on", True),
]

_COMMITTEE_RELATION_FIELDS: list[tuple[str, str, bool]] = [
    ("impacted_objects", "references", True),
]

_FOLDER_TO_TYPE: dict[str, str] = {
    "adrs": "adr",
    "systems": "system",
    "incidents": "incident",
    "policies": "policy",
    "committee": "committee",
}

_TYPE_TO_FIELDS: dict[str, list[tuple[str, str, bool]]] = {
    "adr": _ADR_RELATION_FIELDS,
    "system": _SYSTEM_RELATION_FIELDS,
    "incident": _INCIDENT_RELATION_FIELDS,
    "policy": _POLICY_RELATION_FIELDS,
    "committee": _COMMITTEE_RELATION_FIELDS,
}

_ID_FIELD: dict[str, str] = {
    "adr": "adr_id",
    "system": "system_id",
    "incident": "incident_id",
    "policy": "policy_id",
    "committee": "event_id",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _relation_id(source: str, rtype: str, target: str) -> str:
    return f"{source}:{rtype}:{target}"


def _load_raw_docs() -> list[tuple[str, dict[str, Any]]]:
    results: list[tuple[str, dict[str, Any]]] = []
    for folder_name, doc_type in sorted(_FOLDER_TO_TYPE.items()):
        folder: Path = DATASET_RAW_DIR / folder_name
        if not folder.exists():
            continue
        for yaml_path in sorted(folder.glob("*.yaml")):
            with yaml_path.open(encoding="utf-8") as f:
                doc = yaml.safe_load(f)
            results.append((doc_type, doc))
    return results


# ---------------------------------------------------------------------------
# Source 1: YAML field relations
# ---------------------------------------------------------------------------


def extract_from_yaml_fields() -> list[Relation]:
    """Derive relations from structured YAML fields across all 33 documents."""
    relations: list[Relation] = []
    seen: set[str] = set()

    for doc_type, doc in _load_raw_docs():
        id_field = _ID_FIELD[doc_type]
        source_id: str = doc.get(id_field, "")
        if not source_id:
            continue

        field_defs = _TYPE_TO_FIELDS.get(doc_type, [])
        for yaml_key, rtype, is_list in field_defs:
            value = doc.get(yaml_key)
            if not value:
                continue

            targets: list[str] = value if is_list else [value]
            for target_id in targets:
                if not target_id:
                    continue
                target_id = str(target_id).strip()
                rid = _relation_id(source_id, rtype, target_id)
                if rid in seen:
                    continue
                seen.add(rid)
                relations.append(
                    Relation(
                        relation_id=rid,
                        source_id=source_id,
                        relation_type=rtype,
                        target_id=target_id,
                        source_field=yaml_key,
                        demo_role=None,
                    )
                )

    return relations


# ---------------------------------------------------------------------------
# Source 2: Authored edge list
# ---------------------------------------------------------------------------


def load_edges() -> list[Relation]:
    """Load relations from ``dataset/generated/edges.json``."""
    if not EDGES_PATH.exists():
        return []

    with EDGES_PATH.open(encoding="utf-8") as f:
        edges: list[dict] = json.load(f)

    relations: list[Relation] = []
    for edge in edges:
        source = edge.get("source", "")
        rtype = edge.get("relation", "")
        target = edge.get("target", "")
        if not (source and rtype and target):
            continue
        rid = _relation_id(source, rtype, target)
        relations.append(
            Relation(
                relation_id=rid,
                source_id=source,
                relation_type=rtype,
                target_id=target,
                source_field="edges.json",
                demo_role=edge.get("demo_role"),
            )
        )
    return relations


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def extract_all_relations() -> list[Relation]:
    """Return the merged, deduplicated relation list.

    Edge-list relations take precedence over YAML-derived relations when the
    same (source, relation_type, target) triple appears in both sources.
    This preserves the ``demo_role`` labels from the authored edge list.
    """
    yaml_relations = extract_from_yaml_fields()
    edge_relations = load_edges()

    merged: dict[str, Relation] = {}

    # Start with YAML relations
    for rel in yaml_relations:
        merged[rel.relation_id] = rel

    # Edge-list relations overwrite YAML ones (preserves demo_role)
    for rel in edge_relations:
        merged[rel.relation_id] = rel

    return list(merged.values())
