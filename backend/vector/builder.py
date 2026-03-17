"""Vector index builder — embeds all chunks and writes vector_index.npz.

The builder is a one-shot pipeline step invoked via ``make run-vector-index``
or directly via ``python -m vector.run``.

Design decisions:
- Model: all-MiniLM-L6-v2 (22M params, 384-dim, fast CPU inference, no GPU needed)
- Storage: numpy .npz archive (no external vector DB required)
- Normalisation: L2-normalised embeddings so cosine similarity == dot product
- Determinism: same model + same texts = same embeddings (no randomness)
"""

from __future__ import annotations

import os
import time

import numpy as np

from models.chunk import Chunk
from storage.paths import VECTOR_INDEX_PATH, ensure_processed_dir

DEFAULT_MODEL = "all-MiniLM-L6-v2"


def _get_model_name() -> str:
    """Return the embedding model name, configurable via EMBEDDING_MODEL env var."""
    return os.environ.get("EMBEDDING_MODEL", DEFAULT_MODEL)


def build_vector_index(chunks: list[Chunk]) -> None:
    """Embed all chunk texts and write ``data/processed/vector_index.npz``.

    The output archive contains two parallel arrays:
      - ``embeddings``: float32 ndarray of shape (N, D), L2-normalised
      - ``chunk_ids``:  object ndarray of shape (N,), stable chunk ID strings

    The L2 normalisation means cosine similarity between any two vectors equals
    their dot product — enabling fast retrieval via a single matrix-vector multiply.

    Args:
        chunks: All chunks from the ingestion pipeline (typically 75).
    """
    from rich.console import Console
    from sentence_transformers import SentenceTransformer

    console = Console()
    model_name = _get_model_name()
    console.print(f"[bold cyan]==>>[/bold cyan] Loading embedding model: {model_name}")
    t0 = time.monotonic()
    model = SentenceTransformer(model_name)
    load_elapsed = time.monotonic() - t0
    console.print(f"    [green]✓[/green] Model loaded in {load_elapsed:.2f}s")

    texts = [c.text for c in chunks]
    chunk_ids = np.array([c.chunk_id for c in chunks], dtype=object)

    console.print(f"[bold cyan]==>>[/bold cyan] Encoding {len(texts)} chunks...")
    t0 = time.monotonic()
    embeddings: np.ndarray = model.encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=False,
        batch_size=32,
    )
    embeddings = embeddings.astype(np.float32)
    encode_elapsed = time.monotonic() - t0

    ensure_processed_dir()
    np.savez(
        VECTOR_INDEX_PATH,
        embeddings=embeddings,
        chunk_ids=chunk_ids,
    )

    console.print(
        f"    [green]✓[/green] {len(chunks)} embeddings ({embeddings.shape[1]}-dim) "
        f"encoded in {encode_elapsed:.2f}s"
    )
    console.print(
        f"    [green]✓[/green] Index written to [dim]{VECTOR_INDEX_PATH}[/dim] "
        f"({VECTOR_INDEX_PATH.stat().st_size // 1024} KB)"
    )
