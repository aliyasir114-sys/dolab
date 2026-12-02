"""An older SQLite development database is brought up to date at start, or refused clearly
(app.sqlite_schema; review of #81: create_all never adds a column to an existing table)."""
import pytest
from sqlalchemy import Column, MetaData, Table, create_engine, inspect, text

from app.base import SCHEMA, Base
from app.db import is_sqlite
from app.sqlite_schema import ADDED_COLUMNS, OutdatedDatabase, ensure_sqlite_schema

pytestmark = pytest.mark.skipif(not is_sqlite, reason="SQLite development databases only")


def engine_at(path):
    return create_engine(f"sqlite:///{path}", execution_options={"schema_translate_map": {SCHEMA: None}})


def old_database(path, leave_out):
    """Every table as the current models make it, except `leave_out` (table, column) pairs, which
    are created without those columns, as code from before they existed made them."""
    engine = engine_at(path)
    old = MetaData(schema=SCHEMA)
    for table in Base.metadata.sorted_tables:
        # Name, type, nullability and key only: what the old code's rows need here.
        columns = [Column(c.name, c.type, nullable=c.nullable, primary_key=c.primary_key)
                   for c in table.columns if (table.name, c.name) not in leave_out]
        Table(table.name, old, *columns)
    old.create_all(engine)
    return engine


def test_a_database_from_before_0008_gets_the_profile_version_columns(tmp_path):
    engine = old_database(tmp_path / "old.db", set(ADDED_COLUMNS))
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO users (id, email, password_hash, locale, timezone, account_type, token_version, "
                          "created_at, updated_at) VALUES ('u1', 'a@example.com', 'x', 'ar', 'UTC', 'individual', 0, "
                          "'2026-12-01 00:00:00', '2026-12-01 00:00:00')"))
        conn.execute(text("INSERT INTO profiles (user_id, height_cm, updated_at) VALUES ('u1', 170, '2026-12-01 00:00:00')"))
    added = ensure_sqlite_schema(engine)
    assert set(added) == {f"{t}.{c}" for t, c in ADDED_COLUMNS} | {"ix_deletion_intents_user_id"}
    columns = {t: {c["name"] for c in inspect(engine).get_columns(t)} for t in ("users", "profiles", "deletion_intents")}
    for table, column in ADDED_COLUMNS:
        assert column in columns[table]
    with engine.connect() as conn:  # existing rows start at version 0, as in the migration
        assert conn.execute(text("SELECT profile_version FROM users WHERE id = 'u1'")).scalar() == 0
        assert conn.execute(text("SELECT version FROM profiles WHERE user_id = 'u1'")).scalar() == 0
    assert ensure_sqlite_schema(engine) == []  # once only


def test_a_current_database_is_left_as_it_is(tmp_path):
    engine = engine_at(tmp_path / "new.db")
    Base.metadata.create_all(engine)
    assert ensure_sqlite_schema(engine) == []


def test_any_other_missing_column_stops_the_server_with_a_clear_message(tmp_path):
    engine = old_database(tmp_path / "older.db", {("items", "color_confirmed")})
    with pytest.raises(OutdatedDatabase, match=r"missing items\.color_confirmed.*delete it"):
        ensure_sqlite_schema(engine)


def test_two_servers_starting_on_one_old_database_take_turns(tmp_path, monkeypatch):
    # Review of #81: the check ran before the write transaction, so two starts could both see a
    # column missing and the second failed with "duplicate column". Now both run under the write
    # lock. The first start is paused inside it; the second must wait, then find nothing to add.
    import threading

    from app import sqlite_schema

    path = tmp_path / "shared.db"
    old_database(path, set(ADDED_COLUMNS)).dispose()
    real_columns = sqlite_schema._columns
    inside, go_on = threading.Event(), threading.Event()
    first_thread: list[threading.Thread] = []

    def paused_columns(conn, table):
        if threading.current_thread() is first_thread[0] and not inside.is_set():
            inside.set()  # the first start holds the write lock now
            assert go_on.wait(20)
        return real_columns(conn, table)

    monkeypatch.setattr(sqlite_schema, "_columns", paused_columns)
    results: dict[str, object] = {}

    def start(name):
        try:
            results[name] = ensure_sqlite_schema(engine_at(path))
        except Exception as error:  # noqa: BLE001 - reported below
            results[name] = error

    first = threading.Thread(target=start, args=("first",))
    first_thread.append(first)
    first.start()
    assert inside.wait(20)
    second = threading.Thread(target=start, args=("second",))
    second.start()
    second.join(1.0)
    assert second.is_alive()  # waiting for the lock, not racing
    go_on.set()
    first.join(30)
    second.join(30)
    assert set(results["first"]) == {f"{t}.{c}" for t, c in ADDED_COLUMNS} | {"ix_deletion_intents_user_id"}
    assert results["second"] == []
