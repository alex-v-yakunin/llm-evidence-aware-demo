"""Database connection pool — wraps psycopg3 ConnectionPool.

Usage
-----
The pool is initialised once at application startup via ``init_pool()``
(called from the FastAPI lifespan in ``main.py``) and closed gracefully
at shutdown via ``close_pool()``.

At query time, use ``get_conn()`` as a context manager::

    from db.connection import get_conn

    with get_conn() as conn:
        row = conn.execute("SELECT 1").fetchone()

The pool also works outside the FastAPI process (ingestion pipeline,
vector builder, etc.) — just call ``init_pool()`` before the first use.
``init_pool()`` is idempotent: calling it a second time is a no-op.

Apache AGE
----------
Every connection obtained from the pool has ``search_path`` set to
``ag_catalog, "$user", public`` and the AGE extension loaded.
This is required for Cypher queries via ``ag_catalog.cypher()``.
"""

from __future__ import annotations

import logging
import os
from contextlib import contextmanager
from typing import Generator

import psycopg
import psycopg_pool

logger = logging.getLogger(__name__)

_POOL: psycopg_pool.ConnectionPool | None = None

_DEFAULT_DSN = "postgresql://demo:demo@localhost:5432/evidence_demo"


def _dsn() -> str:
    return os.environ.get("DATABASE_URL", _DEFAULT_DSN)


def _configure_conn(conn: psycopg.Connection) -> None:
    """Configure each connection for AGE compatibility after it is opened."""
    conn.execute("LOAD 'age'")
    conn.execute("SET search_path = ag_catalog, \"$user\", public")
    conn.commit()


def init_pool(min_size: int = 1, max_size: int = 10) -> None:
    """Open the connection pool.  Idempotent — safe to call more than once."""
    global _POOL
    if _POOL is not None:
        return

    dsn = _dsn()
    logger.info("Opening database connection pool → %s", dsn.split("@")[-1])
    _POOL = psycopg_pool.ConnectionPool(
        conninfo=dsn,
        min_size=min_size,
        max_size=max_size,
        configure=_configure_conn,
        open=True,
    )
    logger.info("Connection pool ready (min=%d max=%d)", min_size, max_size)


def close_pool() -> None:
    """Close the connection pool gracefully at application shutdown."""
    global _POOL
    if _POOL is not None:
        _POOL.close()
        _POOL = None
        logger.info("Connection pool closed.")


@contextmanager
def get_conn() -> Generator[psycopg.Connection, None, None]:
    """Yield a checked-out connection from the pool.

    Commits on clean exit; rolls back on exception.
    Re-initialises the pool with defaults if it has not been started yet
    (useful for one-off CLI scripts that skip the FastAPI lifespan).
    """
    global _POOL
    if _POOL is None:
        init_pool()

    with _POOL.connection() as conn:
        yield conn
