"""Entity extractor — rule-based extraction of entities from text chunks.

Two extraction strategies are combined:

1. **Document-ref regex**
   Matches ``ADR-NNN``, ``INC-NNN``, ``SYS-NNN``, ``POL-NNN``, ``COM-NNN``,
   ``TEAM-NNN`` patterns in chunk text. Produces ``document_ref`` or
   ``team_ref`` entities with a ``canonical_id`` equal to the matched ID.

2. **Domain-term dictionary**
   A curated vocabulary of demo-critical concepts. Each term that appears
   (case-insensitive, whole-phrase) in the chunk text produces a
   ``domain_term`` entity.  These terms prime the semantic model in Phase 6.

Entity IDs are stable: ``{chunk_id}:{entity_type}:{slug}``
where ``slug`` is the surface form lowercased with spaces replaced by ``_``.

Duplicate surface forms within the same chunk are deduplicated — one entity
per (chunk_id, entity_type, surface_form) triple.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from models.chunk import Chunk
from models.entity import Entity

# ---------------------------------------------------------------------------
# Document-reference regex
# ---------------------------------------------------------------------------

_DOC_REF_PATTERN = re.compile(
    r"\b(ADR|INC|SYS|POL|COM)-\d{3}\b",
    re.IGNORECASE,
)

_TEAM_REF_PATTERN = re.compile(
    r"\bTEAM-[A-Z]+\b",
    re.IGNORECASE,
)

# IDs that belong to committees (not documents in our corpus but valid actors)
_COMMITTEE_ACTOR_IDS = {"COM-SEC", "COM-FIN", "COM-ARCH"}


def _doc_ref_type(ref: str) -> str:
    prefix = ref.split("-")[0].upper()
    if prefix == "TEAM":
        return "team_ref"
    return "document_ref"


# ---------------------------------------------------------------------------
# Domain-term dictionary
# ---------------------------------------------------------------------------
# Groups correspond to the three canonical demo queries.  Terms are checked
# case-insensitively as whole phrases.

_DOMAIN_TERMS: list[str] = [
    # Q1 — JWT / auth concepts
    "JWT",
    "bearer token",
    "stateless token",
    "revocation registry",
    "token registry",
    "invalidation cascade",
    "distributed session",
    "token expiry",
    "public key rotation",
    # Q2 — payment concepts
    "synchronous API calls",
    "point-to-point integration",
    "direct third-party integration",
    "legacy design",
    "prior approach",
    "idempotency",
    "idempotency key",
    "async payment",
    "duplicate charge",
    # Q3 — CDN / subscriber metrics
    "paying active subscribers",
    "paying subscriber concurrency",
    "subscriber tier",
    "paying user",
    "active users",
    "monthly active users",
    "registered users",
    "user activation rate",
    "CDN autoscaling",
    "CDN capacity",
    "subscriber concurrency",
    # General platform terms
    "AuthService",
    "PaymentService",
    "LedgerService",
    "CDNService",
    "UserService",
    "StreamingOrchestrator",
    "Mobile API Gateway",
    "Web API Gateway",
    "NotificationService",
]

# Pre-compile case-insensitive whole-phrase patterns
# Sort by length descending so longer phrases match before shorter substrings
_DOMAIN_TERM_PATTERNS: list[tuple[str, re.Pattern]] = [
    (term, re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)", re.IGNORECASE))
    for term in sorted(_DOMAIN_TERMS, key=len, reverse=True)
]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def _make_slug(surface: str) -> str:
    return re.sub(r"\s+", "_", surface.lower())


def extract_entities(chunk: Chunk) -> list[Entity]:
    """Extract all entities from a single chunk.

    Returns one ``Entity`` per unique (entity_type, surface_form) pair found
    in the chunk text. Duplicates within the same chunk are collapsed.
    """
    seen: set[tuple[str, str]] = set()
    entities: list[Entity] = []

    def _add(entity_type: str, surface: str, canonical: str | None = None) -> None:
        key = (entity_type, surface.upper())
        if key in seen:
            return
        seen.add(key)
        slug = _make_slug(surface)
        entities.append(
            Entity(
                entity_id=f"{chunk.chunk_id}:{entity_type}:{slug}",
                chunk_id=chunk.chunk_id,
                doc_id=chunk.doc_id,
                entity_type=entity_type,
                surface_form=surface,
                canonical_id=canonical,
            )
        )

    text = chunk.text

    # 1. Document references
    for match in _DOC_REF_PATTERN.finditer(text):
        ref = match.group(0).upper()
        _add(_doc_ref_type(ref), ref, canonical=ref)

    # 2. Team references
    for match in _TEAM_REF_PATTERN.finditer(text):
        ref = match.group(0).upper()
        _add("team_ref", ref, canonical=ref)

    # 3. Domain terms
    for term, pattern in _DOMAIN_TERM_PATTERNS:
        if pattern.search(text):
            _add("domain_term", term, canonical=None)

    return entities


def extract_all_entities(chunks: Sequence[Chunk]) -> list[Entity]:
    """Extract entities from every chunk in the corpus."""
    all_entities: list[Entity] = []
    for chunk in chunks:
        all_entities.extend(extract_entities(chunk))
    return all_entities
