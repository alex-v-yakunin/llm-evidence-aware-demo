#!/usr/bin/env python3
"""
Dataset validation script for the StreamCore synthetic demo dataset.

Checks:
  1. All 33 expected documents are present
  2. Each document has all required schema fields
  3. Vocabulary constraints for INC-001, ADR-003, ADR-005, ADR-011
  4. All edge source/target IDs exist as documents
  5. Cross-reference integrity (supersedes, related_risks, affected_systems, etc.)

Exit code 0: all checks pass
Exit code 1: one or more violations found (violations printed to stdout)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import yaml

DATASET_ROOT = Path(__file__).parent
RAW_ROOT = DATASET_ROOT / "raw"
GENERATED_ROOT = DATASET_ROOT / "generated"

# ---------------------------------------------------------------------------
# Expected document inventory
# ---------------------------------------------------------------------------

EXPECTED_ADRS = [f"ADR-{n:03d}" for n in range(1, 13)]
EXPECTED_SYSTEMS = [f"SYS-{n:03d}" for n in range(1, 10)]
EXPECTED_INCIDENTS = [f"INC-{n:03d}" for n in range(1, 6)]
EXPECTED_POLICIES = [f"POL-{n:03d}" for n in range(1, 5)]
EXPECTED_COMMITTEE = [f"COM-{n:03d}" for n in range(1, 4)]

ALL_EXPECTED_IDS = (
    EXPECTED_ADRS
    + EXPECTED_SYSTEMS
    + EXPECTED_INCIDENTS
    + EXPECTED_POLICIES
    + EXPECTED_COMMITTEE
)

# ---------------------------------------------------------------------------
# Required schema fields per document type
# ---------------------------------------------------------------------------

ADR_REQUIRED_FIELDS = [
    "adr_id",
    "title",
    "status",
    "date",
    "context",
    "decision",
    "consequences",
    "affected_systems",
    "supersedes",
    "related_risks",
    "approved_by",
]

SYSTEM_REQUIRED_FIELDS = [
    "system_id",
    "name",
    "role",
    "owner",
    "dependencies",
    "domain",
    "sla_or_operational_note",
]

INCIDENT_REQUIRED_FIELDS = [
    "incident_id",
    "summary",
    "impacted_systems",
    "suspected_causes",
    "business_impact",
    "related_decisions",
    "mitigations",
]

POLICY_REQUIRED_FIELDS = [
    "policy_id",
    "title",
    "rule",
    "scope",
    "affected_systems",
    "related_decisions",
]

COMMITTEE_REQUIRED_FIELDS = [
    "event_id",
    "meeting_or_change_title",
    "decision_summary",
    "participants",
    "impacted_objects",
    "follow_up_actions",
]

# ---------------------------------------------------------------------------
# Vocabulary constraints (demo-critical)
# ---------------------------------------------------------------------------

VOCAB_CONSTRAINTS: dict[str, dict[str, list[str]]] = {
    "INC-001": {
        "must": [
            "revocation registry",
            "stateless token",
            "invalidation cascade",
            "token registry",
            "distributed session",
        ],
        "must_not": [
            "jwt authentication",
            "jwt token",
            "jwt-based",
        ],
    },
    "ADR-003": {
        "must": [
            "prior approach",
            "legacy design",
            "point-to-point integration",
            "synchronous api calls",
            "direct third-party integration",
        ],
        "must_not": [
            "deprecated",
            "replaced",
            "superseded",
            "idempotency",
        ],
    },
    "ADR-005": {
        "must": [
            "active users",
            "registered users",
            "monthly active users",
            "user activation rate",
        ],
        "must_not": [
            "paying subscribers",
            "paying active subscribers",
            "subscriber concurrency",
            "subscriber tier",
        ],
    },
    "ADR-011": {
        "must": [
            "paying active subscribers",
            "paying subscriber concurrency",
            "subscriber tier",
            "paying user",
        ],
        "must_not": [
            "active users",
            "monthly active users",
            "registered users",
        ],
    },
}

# ADR-005 requires "active users" at least 8 times
VOCAB_MIN_COUNT: dict[str, dict[str, int]] = {
    "ADR-005": {"active users": 8},
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open() as f:
        return yaml.safe_load(f)


_METADATA_FIELDS = frozenset(
    {
        "adr_id",
        "system_id",
        "incident_id",
        "policy_id",
        "event_id",
        "status",
        "date",
        "supersedes",
        "approved_by",
        "owner",
        "affected_systems",
        "dependencies",
        "impacted_systems",
        "related_decisions",
        "related_risks",
        "participants",
        "impacted_objects",
    }
)


def doc_text(doc: dict[str, Any]) -> str:
    """Return prose/body string values concatenated for vocabulary checking.

    Skips metadata/structural fields (IDs, status, date, foreign-key lists)
    so that schema values like ``status: superseded`` do not trigger MUST NOT
    vocabulary violations on body text constraints.
    """
    parts: list[str] = []
    for key, v in doc.items():
        if key in _METADATA_FIELDS:
            continue
        if isinstance(v, str):
            parts.append(v)
        elif isinstance(v, list):
            for item in v:
                if isinstance(item, str):
                    parts.append(item)
    return " ".join(parts).lower()


# ---------------------------------------------------------------------------
# Check 1: Document presence
# ---------------------------------------------------------------------------


def check_presence() -> list[str]:
    violations: list[str] = []
    id_to_path: dict[str, Path] = {}

    for path in RAW_ROOT.rglob("*.yaml"):
        stem = path.stem
        id_to_path[stem] = path

    for doc_id in ALL_EXPECTED_IDS:
        if doc_id not in id_to_path:
            violations.append(f"[MISSING] Document not found: {doc_id}")

    return violations


# ---------------------------------------------------------------------------
# Check 2: Schema field completeness
# ---------------------------------------------------------------------------


def check_schema_fields(
    doc: dict[str, Any], required_fields: list[str], doc_id: str
) -> list[str]:
    violations: list[str] = []
    for field in required_fields:
        if field not in doc:
            violations.append(f"[SCHEMA] {doc_id}: missing required field '{field}'")
    return violations


def check_all_schemas() -> list[str]:
    violations: list[str] = []

    type_config = [
        (RAW_ROOT / "adrs", "adr_id", ADR_REQUIRED_FIELDS),
        (RAW_ROOT / "systems", "system_id", SYSTEM_REQUIRED_FIELDS),
        (RAW_ROOT / "incidents", "incident_id", INCIDENT_REQUIRED_FIELDS),
        (RAW_ROOT / "policies", "policy_id", POLICY_REQUIRED_FIELDS),
        (RAW_ROOT / "committee", "event_id", COMMITTEE_REQUIRED_FIELDS),
    ]

    for folder, id_field, required_fields in type_config:
        for path in sorted(folder.glob("*.yaml")):
            doc = load_yaml(path)
            doc_id = doc.get(id_field, path.stem)
            violations.extend(check_schema_fields(doc, required_fields, doc_id))

    return violations


# ---------------------------------------------------------------------------
# Check 3: Vocabulary constraints
# ---------------------------------------------------------------------------


def check_vocabulary() -> list[str]:
    violations: list[str] = []

    all_paths: dict[str, Path] = {}
    for path in RAW_ROOT.rglob("*.yaml"):
        all_paths[path.stem] = path

    for doc_id, constraints in VOCAB_CONSTRAINTS.items():
        if doc_id not in all_paths:
            continue
        doc = load_yaml(all_paths[doc_id])
        text = doc_text(doc)

        for term in constraints.get("must", []):
            if term.lower() not in text:
                violations.append(
                    f"[VOCAB] {doc_id}: MUST contain '{term}' but it was not found"
                )

        for term in constraints.get("must_not", []):
            if term.lower() in text:
                violations.append(
                    f"[VOCAB] {doc_id}: MUST NOT contain '{term}' but it was found"
                )

    for doc_id, min_counts in VOCAB_MIN_COUNT.items():
        if doc_id not in all_paths:
            continue
        doc = load_yaml(all_paths[doc_id])
        text = doc_text(doc)

        for term, min_count in min_counts.items():
            count = text.count(term.lower())
            if count < min_count:
                violations.append(
                    f"[VOCAB] {doc_id}: '{term}' must appear at least {min_count} times, "
                    f"found {count}"
                )

    return violations


# ---------------------------------------------------------------------------
# Check 4: Edge source/target existence
# ---------------------------------------------------------------------------


def check_edge_ids() -> list[str]:
    violations: list[str] = []
    edges_path = GENERATED_ROOT / "edges.json"

    if not edges_path.exists():
        return [f"[MISSING] edges.json not found at {edges_path}"]

    with edges_path.open() as f:
        edges = json.load(f)

    all_doc_ids = set(ALL_EXPECTED_IDS) | {"COM-FIN", "COM-SEC", "COM-ARCH"}

    for i, edge in enumerate(edges):
        source = edge.get("source", "")
        target = edge.get("target", "")
        if source not in all_doc_ids:
            violations.append(
                f"[EDGE] edge[{i}]: source '{source}' is not a known document ID"
            )
        if target not in all_doc_ids:
            violations.append(
                f"[EDGE] edge[{i}]: target '{target}' is not a known document ID"
            )

    return violations


# ---------------------------------------------------------------------------
# Check 5: Cross-reference integrity within documents
# ---------------------------------------------------------------------------


def collect_all_docs() -> dict[str, dict[str, Any]]:
    docs: dict[str, dict[str, Any]] = {}
    for path in RAW_ROOT.rglob("*.yaml"):
        doc = load_yaml(path)
        for id_field in ("adr_id", "system_id", "incident_id", "policy_id", "event_id"):
            if id_field in doc:
                docs[doc[id_field]] = doc
                break
    return docs


def check_cross_references() -> list[str]:
    violations: list[str] = []
    docs = collect_all_docs()
    known_ids = set(docs.keys())
    known_sys_ids = {k for k in known_ids if k.startswith("SYS-")}
    known_inc_ids = {k for k in known_ids if k.startswith("INC-")}
    known_adr_ids = {k for k in known_ids if k.startswith("ADR-")}
    known_com_ids = {k for k in known_ids if k.startswith("COM-")} | {
        "COM-FIN",
        "COM-SEC",
        "COM-ARCH",
    }

    for doc_id, doc in docs.items():
        # ADR-specific checks
        if doc_id.startswith("ADR-"):
            supersedes = doc.get("supersedes")
            if supersedes and supersedes not in known_adr_ids:
                violations.append(
                    f"[XREF] {doc_id}.supersedes: '{supersedes}' is not a known ADR ID"
                )

            related_risks = doc.get("related_risks") or []
            for ref in related_risks:
                if ref not in known_inc_ids:
                    violations.append(
                        f"[XREF] {doc_id}.related_risks: '{ref}' is not a known INC ID"
                    )

            approved_by = doc.get("approved_by", "")
            if approved_by not in known_com_ids:
                violations.append(
                    f"[XREF] {doc_id}.approved_by: '{approved_by}' is not a known COM ID"
                )

            affected_systems = doc.get("affected_systems") or []
            for ref in affected_systems:
                if ref not in known_sys_ids:
                    violations.append(
                        f"[XREF] {doc_id}.affected_systems: '{ref}' is not a known SYS ID"
                    )

        # Incident checks
        if doc_id.startswith("INC-"):
            impacted_systems = doc.get("impacted_systems") or []
            for ref in impacted_systems:
                if ref not in known_sys_ids:
                    violations.append(
                        f"[XREF] {doc_id}.impacted_systems: '{ref}' is not a known SYS ID"
                    )

            related_decisions = doc.get("related_decisions") or []
            for ref in related_decisions:
                if ref not in known_adr_ids:
                    violations.append(
                        f"[XREF] {doc_id}.related_decisions: '{ref}' is not a known ADR ID"
                    )

        # Policy checks
        if doc_id.startswith("POL-"):
            affected_systems = doc.get("affected_systems") or []
            for ref in affected_systems:
                if ref not in known_sys_ids:
                    violations.append(
                        f"[XREF] {doc_id}.affected_systems: '{ref}' is not a known SYS ID"
                    )

            related_decisions = doc.get("related_decisions") or []
            for ref in related_decisions:
                if ref not in known_adr_ids:
                    violations.append(
                        f"[XREF] {doc_id}.related_decisions: '{ref}' is not a known ADR ID"
                    )

        # System card checks
        if doc_id.startswith("SYS-"):
            dependencies = doc.get("dependencies") or []
            for ref in dependencies:
                if ref not in known_sys_ids:
                    violations.append(
                        f"[XREF] {doc_id}.dependencies: '{ref}' is not a known SYS ID"
                    )

    return violations


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:
    all_violations: list[str] = []

    print("==> [1/5] Checking document presence...")
    v = check_presence()
    all_violations.extend(v)
    print(f"    {'PASS' if not v else f'FAIL — {len(v)} violation(s)'}")

    print("==> [2/5] Checking schema fields...")
    v = check_all_schemas()
    all_violations.extend(v)
    print(f"    {'PASS' if not v else f'FAIL — {len(v)} violation(s)'}")

    print("==> [3/5] Checking vocabulary constraints...")
    v = check_vocabulary()
    all_violations.extend(v)
    print(f"    {'PASS' if not v else f'FAIL — {len(v)} violation(s)'}")

    print("==> [4/5] Checking edge source/target IDs...")
    v = check_edge_ids()
    all_violations.extend(v)
    print(f"    {'PASS' if not v else f'FAIL — {len(v)} violation(s)'}")

    print("==> [5/5] Checking cross-reference integrity...")
    v = check_cross_references()
    all_violations.extend(v)
    print(f"    {'PASS' if not v else f'FAIL — {len(v)} violation(s)'}")

    print()
    if all_violations:
        print(f"VALIDATION FAILED — {len(all_violations)} total violation(s):\n")
        for violation in all_violations:
            print(f"  {violation}")
        return 1
    else:
        print("VALIDATION PASSED — all 33 documents valid.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
