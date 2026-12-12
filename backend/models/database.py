from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from backend.config.settings import get_settings

_settings = get_settings()
_engine_kwargs: dict = {"echo": False}
if not _settings.database_url.startswith("sqlite"):
    _engine_kwargs.update(
        pool_size=20,
        max_overflow=10,
        # Supabase pooler (PgBouncer transaction mode) doesn't support
        # prepared statements — disable asyncpg's statement cache.
        connect_args={"statement_cache_size": 0},
    )

engine = create_async_engine(_settings.database_url, **_engine_kwargs)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # `create_all` doesn't ALTER existing tables, so the columns added
        # in later versions need an idempotent add-column pass. This keeps
        # local SQLite + Supabase Postgres deployments upgrading in place
        # without bringing in Alembic for a single column set.
        await conn.run_sync(_ensure_added_columns)


# Columns added after the initial schema. Each tuple: (table, column, type_sql).
# Type SQL uses portable spellings; the helper rewrites JSONB → TEXT for SQLite.
_ADDITIVE_COLUMNS: list[tuple[str, str, str]] = [
    ("eval_runs", "dataset_id", "UUID"),
    ("eval_runs", "guardrail_config", "JSONB"),
    ("eval_runs", "provider_config", "JSONB"),
    ("eval_runs", "completed_count", "INTEGER DEFAULT 0"),
    ("eval_runs", "sequence_num", "INTEGER"),
    ("eval_runs", "error_message", "TEXT"),
    ("prompt_results", "case_id", "UUID"),
    ("prompt_results", "sequence_num", "INTEGER"),
]


def _ensure_added_columns(conn) -> None:
    from sqlalchemy import inspect, text

    dialect = conn.dialect.name
    inspector = inspect(conn)

    for table, column, type_sql in _ADDITIVE_COLUMNS:
        if not inspector.has_table(table):
            continue
        existing = {c["name"] for c in inspector.get_columns(table)}
        if column in existing:
            continue
        sql_type = type_sql
        if dialect != "postgresql":
            sql_type = sql_type.replace("JSONB", "TEXT").replace("UUID", "CHAR(36)")
        conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {sql_type}"))

    # Backfill sequence_num on any rows where it's still NULL — happens
    # the first time someone upgrades a deployment that has historical
    # data. Idempotent: only touches rows that are missing the value.
    _backfill_sequence_nums(conn, dialect)


def _backfill_sequence_nums(conn, dialect: str) -> None:
    from sqlalchemy import inspect, text

    inspector = inspect(conn)
    if not inspector.has_table("eval_runs"):
        return

    # ---- eval_runs.sequence_num ----
    eval_cols = {c["name"] for c in inspector.get_columns("eval_runs")}
    if "sequence_num" in eval_cols:
        # Use a window function on Postgres; fall back to a correlated
        # subquery on SQLite. Both are idempotent — they only update NULLs.
        if dialect == "postgresql":
            conn.execute(
                text("""
                WITH ordered AS (
                    SELECT run_id, ROW_NUMBER() OVER (ORDER BY created_at, run_id) AS rn
                    FROM eval_runs
                    WHERE sequence_num IS NULL
                )
                UPDATE eval_runs er
                SET sequence_num = (
                    SELECT COALESCE(MAX(sequence_num), 0) FROM eval_runs
                ) + ordered.rn
                FROM ordered
                WHERE er.run_id = ordered.run_id
            """)
            )
        else:
            # SQLite path: assign rowids in created_at order.
            rows = conn.execute(
                text("""
                SELECT run_id FROM eval_runs
                WHERE sequence_num IS NULL
                ORDER BY created_at, run_id
            """)
            ).fetchall()
            existing_max = (
                conn.execute(text("SELECT COALESCE(MAX(sequence_num), 0) FROM eval_runs")).scalar()
                or 0
            )
            for i, (rid,) in enumerate(rows, start=1):
                conn.execute(
                    text("UPDATE eval_runs SET sequence_num = :n WHERE run_id = :rid"),
                    {"n": existing_max + i, "rid": rid},
                )

    # ---- prompt_results.sequence_num (per-run ordinal) ----
    if not inspector.has_table("prompt_results"):
        return
    pr_cols = {c["name"] for c in inspector.get_columns("prompt_results")}
    if "sequence_num" not in pr_cols:
        return

    if dialect == "postgresql":
        conn.execute(
            text("""
            WITH ordered AS (
                SELECT result_id,
                       ROW_NUMBER() OVER (
                           PARTITION BY run_id
                           ORDER BY created_at, result_id
                       ) AS rn
                FROM prompt_results
                WHERE sequence_num IS NULL
            )
            UPDATE prompt_results pr
            SET sequence_num = ordered.rn
            FROM ordered
            WHERE pr.result_id = ordered.result_id
        """)
        )
    else:
        run_ids = conn.execute(
            text("""
            SELECT DISTINCT run_id FROM prompt_results WHERE sequence_num IS NULL
        """)
        ).fetchall()
        for (rid,) in run_ids:
            rows = conn.execute(
                text("""
                    SELECT result_id FROM prompt_results
                    WHERE run_id = :rid AND sequence_num IS NULL
                    ORDER BY created_at, result_id
                """),
                {"rid": rid},
            ).fetchall()
            for i, (result_id,) in enumerate(rows, start=1):
                conn.execute(
                    text("UPDATE prompt_results SET sequence_num = :n WHERE result_id = :rid"),
                    {"n": i, "rid": result_id},
                )
