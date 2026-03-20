"""Vector index builder — embeds all chunks and writes embeddings to PostgreSQL.

Instead of writing a .npz file, each chunk's vector is stored in the
``chunks.embedding`` column (type ``vector(384)``) using pgvector.

After all embeddings are written, an IVFFlat ANN index is created (or
replaced) on the column so that cosine-distance queries are fast.

Run via:
    make run-vector-index
    # or directly:
    cd backend && uv run python -m vector.run
"""

from __future__ import annotations

import logging
import os
import time

from models.chunk import Chunk

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "all-MiniLM-L6-v2"


def _get_model_name() -> str:
    return os.environ.get("EMBEDDING_MODEL", DEFAULT_MODEL)


def build_vector_index(chunks: list[Chunk]) -> None:
    """Embed all chunks and store the vectors in ``chunks.embedding``.

    Args:
        chunks: All chunks from the ingestion pipeline.
    """
    from pgvector.psycopg import register_vector
    from rich.console import Console
    from sentence_transformers import SentenceTransformer

    from db.connection import get_conn

    console = Console()
    model_name = _get_model_name()
    console.print(f"[bold cyan]==>>[/bold cyan] Loading embedding model: {model_name}")
    t0 = time.monotonic()
    model = SentenceTransformer(model_name)
    console.print(f"    [green]✓[/green] Model loaded in {time.monotonic() - t0:.2f}s")

    texts = [c.text for c in chunks]
    console.print(f"[bold cyan]==>>[/bold cyan] Encoding {len(texts)} chunks...")
    t0 = time.monotonic()
    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=False,
        batch_size=32,
    )
    console.print(f"    [green]✓[/green] Encoded in {time.monotonic() - t0:.2f}s")

    console.print("[bold cyan]==>>[/bold cyan] Writing embeddings to PostgreSQL...")
    t0 = time.monotonic()
    with get_conn() as conn:
        register_vector(conn)
        with conn.cursor() as cur:
            cur.executemany(
                "UPDATE chunks SET embedding = %s WHERE chunk_id = %s",
                [(emb, chunk.chunk_id) for emb, chunk in zip(embeddings, chunks)],
            )

            # (Re-)create the IVFFlat ANN index.  The index requires at least
            # one row and ideally more rows than `lists`; with ~75 chunks,
            # lists=10 is appropriate.
            cur.execute(
                "DROP INDEX IF EXISTS idx_chunks_embedding_ivfflat"
            )
            cur.execute(
                """
                CREATE INDEX idx_chunks_embedding_ivfflat
                ON chunks USING ivfflat (embedding vector_cosine_ops)
                WITH (lists = 10)
                """
            )

    elapsed = time.monotonic() - t0
    console.print(
        f"    [green]✓[/green] {len(chunks)} embeddings written and index created "
        f"in {elapsed:.2f}s"
    )
