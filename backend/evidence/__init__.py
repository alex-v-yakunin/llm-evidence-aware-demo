"""Evidence package.

Provides:
  select_evidence       — main pipeline: query + context → claims + evidence bundle
  CLAIM_REGISTRY        — ordered list of all 9 ClaimDefinition objects
  CLAIMS_BY_QUERY       — dict: "Q1"/"Q2"/"Q3" → list[ClaimDefinition]
  ClaimDefinition       — dataclass for a single claim specification
  build_provenance_links — doc-level provenance records for selected context
  build_lineage_links    — upstream lineage events for selected context
  reset_linker_caches    — clear provenance/lineage file caches (for tests)
"""

from evidence.claims import CLAIM_REGISTRY, CLAIMS_BY_QUERY, ClaimDefinition
from evidence.linker import (
    build_lineage_links,
    build_lineage_links_for_claims,
    build_provenance_links,
    reset_linker_caches,
)
from evidence.selector import select_evidence

__all__ = [
    "select_evidence",
    "CLAIM_REGISTRY",
    "CLAIMS_BY_QUERY",
    "ClaimDefinition",
    "build_provenance_links",
    "build_lineage_links",
    "build_lineage_links_for_claims",
    "reset_linker_caches",
]
