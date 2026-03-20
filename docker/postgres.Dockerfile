# ============================================================
# PostgreSQL image — LLM Evidence-Aware Demo
# Extends postgres:16-bookworm with two extensions:
#   - pgvector  (vector similarity search)
#   - Apache AGE (property graph / Cypher queries)
# ============================================================

FROM postgres:16-bookworm

# ── Build dependencies ──────────────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        flex \
        bison \
        postgresql-server-dev-16 \
        git \
        curl \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# ── pgvector ────────────────────────────────────────────────
# Pin the version so builds are reproducible.
ARG PGVECTOR_VERSION=0.8.0

RUN cd /tmp \
    && curl -fsSL "https://github.com/pgvector/pgvector/archive/refs/tags/v${PGVECTOR_VERSION}.tar.gz" \
       | tar -xz \
    && cd "pgvector-${PGVECTOR_VERSION}" \
    && make \
    && make install \
    && cd / && rm -rf /tmp/pgvector-${PGVECTOR_VERSION}

# ── Apache AGE ──────────────────────────────────────────────
# AGE 1.6.0 is the latest release with PG16 support.
# Tag format on GitHub: PG16/v{VERSION}-rc0
ARG AGE_VERSION=1.6.0

RUN cd /tmp \
    && curl -fsSL "https://github.com/apache/age/releases/download/PG16/v${AGE_VERSION}-rc0/apache-age-${AGE_VERSION}-src.tar.gz" \
       | tar -xz \
    && cd "apache-age-${AGE_VERSION}" \
    && make PG_CONFIG=/usr/lib/postgresql/16/bin/pg_config \
    && make PG_CONFIG=/usr/lib/postgresql/16/bin/pg_config install \
    && cd / && rm -rf /tmp/apache-age-${AGE_VERSION}

# ── Init scripts ─────────────────────────────────────────────
# docker-entrypoint-initdb.d/ is executed on first container start.
# Scripts are run in lexicographic order; 01-schema.sql creates all tables.
COPY docker/init-db/ /docker-entrypoint-initdb.d/
