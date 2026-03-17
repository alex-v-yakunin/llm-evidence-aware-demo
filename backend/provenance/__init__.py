"""Provenance package — agent registry and provenance record generation."""

from provenance.agents import (
    AGENTS,
    APPROVED_BY_MAP,
    DOC_AUTHOR_MAP,
    TRUST_NOTES,
    get_agent,
    get_trust_note,
)
from provenance.generator import (
    generate_all_provenance,
    generate_chunk_provenance,
    generate_document_provenance,
    generate_entity_provenance,
    generate_relation_provenance,
)

__all__ = [
    "AGENTS",
    "APPROVED_BY_MAP",
    "DOC_AUTHOR_MAP",
    "TRUST_NOTES",
    "generate_all_provenance",
    "generate_chunk_provenance",
    "generate_document_provenance",
    "generate_entity_provenance",
    "generate_relation_provenance",
    "get_agent",
    "get_trust_note",
]
