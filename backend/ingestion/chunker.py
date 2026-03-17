"""Chunker — converts raw YAML documents into text Chunk objects.

Chunking strategy (field-level, one chunk per meaningful prose field):

  ADR       : context, decision, consequences          → 3 chunks per doc
  System    : role, sla_or_operational_note            → 2 chunks per doc
  Incident  : summary, business_impact                 → 2 chunks per doc
  Policy    : rule, scope                              → 2 chunks per doc
  Committee : decision_summary                         → 1 chunk  per doc

Expected total: 36 + 18 + 10 + 8 + 3 = 75 chunks from 33 documents.

Chunk IDs are stable across runs: ``{doc_id}:{field_name}``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from models.chunk import Chunk
from storage.paths import DATASET_RAW_DIR

# ---------------------------------------------------------------------------
# Field maps: doc_type → ordered list of (field_name, yaml_key)
# ---------------------------------------------------------------------------

_ADR_FIELDS: list[tuple[str, str]] = [
    ("context", "context"),
    ("decision", "decision"),
    ("consequences", "consequences"),
]

_SYSTEM_FIELDS: list[tuple[str, str]] = [
    ("role", "role"),
    ("sla", "sla_or_operational_note"),
]

_INCIDENT_FIELDS: list[tuple[str, str]] = [
    ("summary", "summary"),
    ("impact", "business_impact"),
]

_POLICY_FIELDS: list[tuple[str, str]] = [
    ("rule", "rule"),
    ("scope", "scope"),
]

_COMMITTEE_FIELDS: list[tuple[str, str]] = [
    ("summary", "decision_summary"),
]

_FIELD_MAP: dict[str, list[tuple[str, str]]] = {
    "adr": _ADR_FIELDS,
    "system": _SYSTEM_FIELDS,
    "incident": _INCIDENT_FIELDS,
    "policy": _POLICY_FIELDS,
    "committee": _COMMITTEE_FIELDS,
}

# Metadata fields to capture per document type (for Chunk.metadata)
_ADR_METADATA_KEYS = ["title", "status", "date", "affected_systems", "supersedes", "approved_by"]
_SYSTEM_METADATA_KEYS = ["name", "owner", "domain", "dependencies"]
_INCIDENT_METADATA_KEYS = ["impacted_systems", "related_decisions"]
_POLICY_METADATA_KEYS = ["title", "affected_systems", "related_decisions"]
_COMMITTEE_METADATA_KEYS = ["meeting_or_change_title", "participants", "impacted_objects"]

_METADATA_MAP: dict[str, list[str]] = {
    "adr": _ADR_METADATA_KEYS,
    "system": _SYSTEM_METADATA_KEYS,
    "incident": _INCIDENT_METADATA_KEYS,
    "policy": _POLICY_METADATA_KEYS,
    "committee": _COMMITTEE_METADATA_KEYS,
}

# Map doc_type → id field name in the YAML
_ID_FIELD: dict[str, str] = {
    "adr": "adr_id",
    "system": "system_id",
    "incident": "incident_id",
    "policy": "policy_id",
    "committee": "event_id",
}

# Map subfolder name → doc_type
_FOLDER_TO_TYPE: dict[str, str] = {
    "adrs": "adr",
    "systems": "system",
    "incidents": "incident",
    "policies": "policy",
    "committee": "committee",
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def load_all_documents() -> list[tuple[str, dict[str, Any]]]:
    """Load all 33 raw YAML documents.

    Returns a list of ``(doc_type, doc_dict)`` tuples in stable order
    (folder alphabetical, then filename alphabetical within each folder).
    """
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


def chunk_document(doc_type: str, doc: dict[str, Any]) -> list[Chunk]:
    """Produce Chunk objects for a single document.

    Each prose field listed in ``_FIELD_MAP[doc_type]`` becomes one chunk.
    Fields that are missing or empty in the YAML are skipped silently.
    """
    id_field = _ID_FIELD[doc_type]
    doc_id: str = doc[id_field]
    fields = _FIELD_MAP[doc_type]
    meta_keys = _METADATA_MAP[doc_type]

    metadata = {k: doc.get(k) for k in meta_keys if doc.get(k) is not None}
    metadata["doc_type"] = doc_type

    chunks: list[Chunk] = []
    for field_name, yaml_key in fields:
        text = doc.get(yaml_key)
        if not text:
            continue
        # YAML multi-line strings may carry leading/trailing whitespace
        text = str(text).strip()
        if not text:
            continue
        chunks.append(
            Chunk(
                chunk_id=f"{doc_id}:{field_name}",
                doc_id=doc_id,
                doc_type=doc_type,
                field_name=field_name,
                text=text,
                metadata=metadata,
            )
        )
    return chunks


def chunk_all() -> list[Chunk]:
    """Load all documents and chunk every one.

    Returns the complete list of chunks for the corpus.
    """
    all_chunks: list[Chunk] = []
    for doc_type, doc in load_all_documents():
        all_chunks.extend(chunk_document(doc_type, doc))
    return all_chunks
