"""Tests for the ingestion chunker.

Verifies that:
  - All 33 documents produce at least one chunk each
  - The expected total of 75 chunks is produced
  - Chunk IDs follow the '{doc_id}:{field_name}' convention
  - Demo-critical vocabulary constraints are preserved in chunk text
  - INC-001 never contains "jwt" in any chunk
  - ADR-003 never contains "superseded" / "deprecated" / "async" / "idempotency" in body chunks
  - ADR-005 contains "active users" ≥ 8 times across its chunks
  - ADR-011 contains "paying active subscribers" in at least one chunk
  - ADR-011 never contains "active users" or "monthly active users" in body chunks
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Add backend to the import path when running tests from the project root
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "backend"))

from ingestion.chunker import chunk_all, chunk_document, load_all_documents


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def all_chunks():
    return chunk_all()


@pytest.fixture(scope="module")
def chunks_by_doc(all_chunks):
    result: dict[str, list] = {}
    for chunk in all_chunks:
        result.setdefault(chunk.doc_id, []).append(chunk)
    return result


# ---------------------------------------------------------------------------
# Count checks
# ---------------------------------------------------------------------------


def test_total_chunk_count(all_chunks):
    """Expect exactly 75 chunks from 33 documents."""
    assert len(all_chunks) == 75, (
        f"Expected 75 chunks, got {len(all_chunks)}. "
        "Check that all 33 documents are present and all required fields are populated."
    )


def test_all_33_documents_represented(chunks_by_doc):
    """Every one of the 33 expected document IDs has at least one chunk."""
    expected_ids = (
        [f"ADR-{n:03d}" for n in range(1, 13)]
        + [f"SYS-{n:03d}" for n in range(1, 10)]
        + [f"INC-{n:03d}" for n in range(1, 6)]
        + [f"POL-{n:03d}" for n in range(1, 5)]
        + [f"COM-{n:03d}" for n in range(1, 4)]
    )
    missing = [doc_id for doc_id in expected_ids if doc_id not in chunks_by_doc]
    assert not missing, f"Missing chunks for documents: {missing}"


def test_adr_chunk_count(chunks_by_doc):
    """Each ADR should produce exactly 3 chunks (context, decision, consequences)."""
    for n in range(1, 13):
        doc_id = f"ADR-{n:03d}"
        chunks = chunks_by_doc[doc_id]
        field_names = {c.field_name for c in chunks}
        assert field_names == {"context", "decision", "consequences"}, (
            f"{doc_id}: expected fields {{context, decision, consequences}}, got {field_names}"
        )


def test_system_chunk_count(chunks_by_doc):
    """Each system card should produce exactly 2 chunks (role, sla)."""
    for n in range(1, 10):
        doc_id = f"SYS-{n:03d}"
        chunks = chunks_by_doc[doc_id]
        field_names = {c.field_name for c in chunks}
        assert field_names == {"role", "sla"}, (
            f"{doc_id}: expected fields {{role, sla}}, got {field_names}"
        )


def test_incident_chunk_count(chunks_by_doc):
    """Each incident should produce exactly 2 chunks (summary, impact)."""
    for n in range(1, 6):
        doc_id = f"INC-{n:03d}"
        chunks = chunks_by_doc[doc_id]
        field_names = {c.field_name for c in chunks}
        assert field_names == {"summary", "impact"}, (
            f"{doc_id}: expected fields {{summary, impact}}, got {field_names}"
        )


def test_policy_chunk_count(chunks_by_doc):
    """Each policy should produce exactly 2 chunks (rule, scope)."""
    for n in range(1, 5):
        doc_id = f"POL-{n:03d}"
        chunks = chunks_by_doc[doc_id]
        field_names = {c.field_name for c in chunks}
        assert field_names == {"rule", "scope"}, (
            f"{doc_id}: expected fields {{rule, scope}}, got {field_names}"
        )


def test_committee_chunk_count(chunks_by_doc):
    """Each committee note should produce exactly 1 chunk (summary)."""
    for n in range(1, 4):
        doc_id = f"COM-{n:03d}"
        chunks = chunks_by_doc[doc_id]
        assert len(chunks) == 1, f"{doc_id}: expected 1 chunk, got {len(chunks)}"
        assert chunks[0].field_name == "summary"


# ---------------------------------------------------------------------------
# Chunk ID format
# ---------------------------------------------------------------------------


def test_chunk_ids_follow_convention(all_chunks):
    """All chunk IDs must follow '{doc_id}:{field_name}' format."""
    for chunk in all_chunks:
        assert chunk.chunk_id == f"{chunk.doc_id}:{chunk.field_name}", (
            f"Bad chunk_id: {chunk.chunk_id!r}"
        )


def test_chunk_ids_are_unique(all_chunks):
    ids = [c.chunk_id for c in all_chunks]
    assert len(ids) == len(set(ids)), "Duplicate chunk IDs found"


# ---------------------------------------------------------------------------
# Demo-critical vocabulary constraint checks
# ---------------------------------------------------------------------------


def test_inc001_never_uses_jwt(chunks_by_doc):
    """INC-001 must not contain 'jwt' in any chunk (ensures vector miss for Q1)."""
    for chunk in chunks_by_doc["INC-001"]:
        assert "jwt" not in chunk.text.lower(), (
            f"INC-001:{chunk.field_name} contains 'JWT' — breaks demo Q1 vector miss scenario"
        )


def test_adr003_no_forbidden_words(chunks_by_doc):
    """ADR-003 body chunks must not contain deprecated/superseded/async/idempotency."""
    forbidden = ["deprecated", "superseded", "async", "idempotency"]
    for chunk in chunks_by_doc["ADR-003"]:
        text_lower = chunk.text.lower()
        for word in forbidden:
            assert word not in text_lower, (
                f"ADR-003:{chunk.field_name} contains forbidden word '{word}' — "
                "breaks demo Q2 vector miss scenario"
            )


def test_adr005_active_users_density(chunks_by_doc):
    """ADR-005 must contain 'active users' ≥ 8 times across all its chunks."""
    full_text = " ".join(c.text.lower() for c in chunks_by_doc["ADR-005"])
    count = full_text.count("active users")
    assert count >= 8, (
        f"ADR-005 contains 'active users' only {count} times (need ≥8) — "
        "breaks demo Q3 false-positive scenario"
    )


def test_adr005_no_paying_subscriber_terms(chunks_by_doc):
    """ADR-005 must not mention paying subscribers / subscriber tier."""
    forbidden = ["paying subscribers", "paying active subscribers", "subscriber concurrency", "subscriber tier"]
    for chunk in chunks_by_doc["ADR-005"]:
        text_lower = chunk.text.lower()
        for term in forbidden:
            assert term not in text_lower, (
                f"ADR-005:{chunk.field_name} contains '{term}' — "
                "breaks semantic false-positive contrast with ADR-011"
            )


def test_adr011_contains_paying_subscriber_terms(chunks_by_doc):
    """ADR-011 must contain 'paying active subscribers' in at least one chunk."""
    full_text = " ".join(c.text.lower() for c in chunks_by_doc["ADR-011"])
    assert "paying active subscribers" in full_text, (
        "ADR-011 does not contain 'paying active subscribers' — "
        "breaks demo Q3 semantic resolution scenario"
    )


def test_adr011_no_active_users_terms(chunks_by_doc):
    """ADR-011 body chunks must not contain 'active users', 'monthly active users',
    or 'registered users'."""
    forbidden = ["active users", "monthly active users", "registered users"]
    for chunk in chunks_by_doc["ADR-011"]:
        text_lower = chunk.text.lower()
        for term in forbidden:
            assert term not in text_lower, (
                f"ADR-011:{chunk.field_name} contains '{term}' — "
                "breaks semantic disambiguation for Q3"
            )


# ---------------------------------------------------------------------------
# Metadata checks
# ---------------------------------------------------------------------------


def test_adr_chunks_have_title_metadata(chunks_by_doc):
    """All ADR chunks should carry a 'title' in metadata."""
    for n in range(1, 13):
        doc_id = f"ADR-{n:03d}"
        for chunk in chunks_by_doc[doc_id]:
            assert "title" in chunk.metadata, (
                f"{chunk.chunk_id} missing 'title' in metadata"
            )


def test_chunks_have_doc_type_metadata(all_chunks):
    """All chunks should carry 'doc_type' in metadata."""
    for chunk in all_chunks:
        assert "doc_type" in chunk.metadata, (
            f"{chunk.chunk_id} missing 'doc_type' in metadata"
        )
