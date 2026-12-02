"""Bring a SQLite database made by an earlier version of the code up to date, or refuse to start.

SQLite is for local development and the quick test run only (PostgreSQL schemas come from the
migrations alone). create_all() creates missing tables but never adds a column to a table that
already exists, so a database made before migration 0008 lacked the profile version columns and
the server failed on its first query (review of #81). Here the columns this code added since
then are added in place, with the defaults the migrations use; anything else missing stops the
server with a clear message instead of an error later.

What SQLite cannot do in place is not done: the check constraint of migration 0008 on
deletion_intents is not added to an older database (it holds no profile intent yet, and only
development uses it). Delete the development database to get every constraint.
"""
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

from .base import Base

# (table, column): the SQLite column definition. Only columns added after a table first existed.
ADDED_COLUMNS = {
    ("users", "profile_version"): "BIGINT NOT NULL DEFAULT 0",  # migration 0008
    ("profiles", "version"): "BIGINT NOT NULL DEFAULT 0",  # migration 0008
    ("deletion_intents", "profile_version"): "BIGINT",  # migration 0008
    ("deletion_intents", "confirmed_at"): "DATETIME",  # migration 0008
}
ADDED_INDEXES = {
    "ix_deletion_intents_user_id": "CREATE INDEX IF NOT EXISTS ix_deletion_intents_user_id "
                                   "ON deletion_intents (user_id, entity_type)",  # migration 0008
}


class OutdatedDatabase(RuntimeError):
    pass


def ensure_sqlite_schema(engine: Engine) -> list[str]:
    """Create missing tables, add the known missing columns and indexes; return what was added."""
    Base.metadata.create_all(engine)
    added: list[str] = []
    existing = inspect(engine)
    missing = []
    for table in Base.metadata.sorted_tables:
        have = {c["name"] for c in existing.get_columns(table.name)}
        for column in table.columns:
            if column.name not in have:
                missing.append((table.name, column.name))
    unknown = [m for m in missing if m not in ADDED_COLUMNS]
    if unknown:
        raise OutdatedDatabase(
            "this SQLite database is older than the code and cannot be brought up to date in place "
            f"(missing {', '.join(f'{t}.{c}' for t, c in unknown)}). It is for development only: "
            "delete it and start again.")
    with engine.begin() as conn:
        for table, column in missing:
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ADDED_COLUMNS[(table, column)]}"))
            added.append(f"{table}.{column}")
        for name, statement in ADDED_INDEXES.items():
            if name not in {i["name"] for i in inspect(conn).get_indexes("deletion_intents")}:
                conn.execute(text(statement))
                added.append(name)
    return added
