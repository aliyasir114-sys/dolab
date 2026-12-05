"""The user's change counter, the sync's deletion records, and dolab.apply_deletion writing them
(plan 4.8.2; docs/proposals/step-d-sync-contract.md, request D2a; notice #100).

- users.change_seq: every changed item, item photo and wear log, and every deletion record, takes
  the next value under the user's row lock (app.sync). users.tombstone_floor: the highest seq of
  a purged deletion record (none are purged yet).
- items.seq, item_photos.seq, wear_logs.seq, each with an index on (user_id, seq). Existing rows
  are numbered 1, 2, ... per user, oldest first, and users.change_seq is set to their count, so a
  first sync from cursor 0 finds them all.
- dolab.tombstones (entity_type, entity_id, user_id, seq, deleted_at): identifiers only.
- dolab.apply_deletion (same signature) locks the user's row FOR NO KEY UPDATE instead of FOR KEY
  SHARE for an item or a photo, and writes one deletion record for it with the next change
  number, in the deletion's own transaction: the server, the reconciliation and the restore all
  go through it. An account deletion removes the user's records.
- Privileges: dolab_deleter may INSERT and DELETE deletion records (SELECT on user_id, for the
  DELETE), and read and raise users.change_seq; its UPDATE on users.updated_at, which it had only
  to lock the row (0005), moves to change_seq (docs/WORKLOG.md, step D). dolab_app may read the
  records and nothing more; it raises change_seq with its full rights on users.
- The downgrade refuses once any change number was handed out (as 0008 and 0012 do): a device
  holding a cursor would miss changes numbered again from 1.
"""
import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic import op

from dbtools.deleter_functions import replace_deleter_function

revision = "0013_sync_sequence"
down_revision = "0012_item_versions"
branch_labels = None
depends_on = None

S = "dolab"
APPLY_SIGNATURE = "dolab.apply_deletion(text, uuid, uuid)"
SYNCED = ("items", "item_photos", "wear_logs")

APPLY_DELETION = r"""
CREATE OR REPLACE FUNCTION dolab.apply_deletion(p_entity_type text, p_entity_id uuid, p_user_id uuid)
RETURNS SETOF text
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, dolab
AS $fn$
DECLARE
    v_entity text := p_entity_id::text;
    v_user text := p_user_id::text;
    v_keys text[];
    v_seq bigint;
BEGIN
    IF p_entity_type IS NULL OR p_entity_id IS NULL OR p_user_id IS NULL THEN
        RAISE EXCEPTION 'apply_deletion: arguments must not be null' USING ERRCODE = 'null_value_not_allowed';
    END IF;
    CASE p_entity_type
    WHEN 'item' THEN
        -- Every path takes the user's row before any other lock (review of #60, 4aeb4a4): here
        -- FOR NO KEY UPDATE (migration 0013: the deletion takes the user's next change number,
        -- like every write to the user's synced rows), then the item. An account deletion locks
        -- the user's row FOR UPDATE first and then deletes the photos, then the items; with the
        -- user's row first in both, the two wait in one direction only.
        -- If the account is deleted first, the item is gone too and this raises no_data_found.
        PERFORM 1 FROM dolab.users u WHERE u.id = v_user FOR NO KEY UPDATE;
        -- Then the item: a photo insert needs FOR KEY SHARE on it, which FOR UPDATE blocks.
        -- An upload already in progress is waited for (and its photo then deleted and queued);
        -- one that comes after waits, then fails on the foreign key.
        PERFORM 1 FROM dolab.items i WHERE i.id = v_entity AND i.user_id = v_user FOR UPDATE;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'apply_deletion: no such item for this user' USING ERRCODE = 'no_data_found';
        END IF;
        -- The keys come from the rows this statement deletes, so every deleted photo is queued.
        WITH gone AS (DELETE FROM dolab.item_photos WHERE item_id = v_entity RETURNING original_key, thumb_key)
        SELECT array_agg(DISTINCT k.key::text) INTO v_keys FROM gone
            CROSS JOIN LATERAL (VALUES (gone.original_key), (gone.thumb_key)) AS k(key);
        DELETE FROM dolab.wear_logs WHERE item_id = v_entity;
        DELETE FROM dolab.item_status_changes WHERE item_id = v_entity;
        DELETE FROM dolab.donation_items WHERE item_id = v_entity;
        DELETE FROM dolab.items WHERE id = v_entity;
        -- The sync's deletion record (migration 0013, decision D-Q3): one for the item; a device
        -- removes its photos and wear logs with it.
        UPDATE dolab.users SET change_seq = change_seq + 1 WHERE id = v_user RETURNING change_seq INTO v_seq;
        INSERT INTO dolab.tombstones (entity_type, entity_id, user_id, seq, deleted_at)
            VALUES ('item', v_entity, v_user, v_seq, now());
    WHEN 'photo' THEN
        PERFORM 1 FROM dolab.users u WHERE u.id = v_user FOR NO KEY UPDATE;  -- users first, as above
        IF NOT EXISTS (SELECT 1 FROM dolab.item_photos p WHERE p.id = v_entity AND p.user_id = v_user) THEN
            RAISE EXCEPTION 'apply_deletion: no such photo for this user' USING ERRCODE = 'no_data_found';
        END IF;
        WITH gone AS (DELETE FROM dolab.item_photos WHERE id = v_entity RETURNING original_key, thumb_key)
        SELECT array_agg(DISTINCT k.key::text) INTO v_keys FROM gone
            CROSS JOIN LATERAL (VALUES (gone.original_key), (gone.thumb_key)) AS k(key);
        UPDATE dolab.users SET change_seq = change_seq + 1 WHERE id = v_user RETURNING change_seq INTO v_seq;
        INSERT INTO dolab.tombstones (entity_type, entity_id, user_id, seq, deleted_at)
            VALUES ('photo', v_entity, v_user, v_seq, now());
    WHEN 'user' THEN
        -- Lock the account first: every new row of the user (a photo, an item, ...) needs
        -- FOR KEY SHARE on it, which FOR UPDATE blocks. Locks are always taken users before items.
        IF v_entity <> v_user THEN
            RAISE EXCEPTION 'apply_deletion: no such account' USING ERRCODE = 'no_data_found';
        END IF;
        PERFORM 1 FROM dolab.users u WHERE u.id = v_user FOR UPDATE;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'apply_deletion: no such account' USING ERRCODE = 'no_data_found';
        END IF;
        WITH gone AS (DELETE FROM dolab.item_photos WHERE user_id = v_user RETURNING original_key, thumb_key)
        SELECT array_agg(DISTINCT k.key::text) INTO v_keys FROM gone
            CROSS JOIN LATERAL (VALUES (gone.original_key), (gone.thumb_key)) AS k(key);
        DELETE FROM dolab.donation_items
            WHERE donation_id IN (SELECT d.id FROM dolab.donations d WHERE d.user_id = v_user);
        DELETE FROM dolab.donations WHERE user_id = v_user;
        DELETE FROM dolab.wear_logs WHERE user_id = v_user;
        DELETE FROM dolab.item_status_changes WHERE user_id = v_user;
        DELETE FROM dolab.items WHERE user_id = v_user;
        DELETE FROM dolab.profiles WHERE user_id = v_user;
        DELETE FROM dolab.refresh_tokens WHERE user_id = v_user;
        DELETE FROM dolab.password_reset_tokens WHERE user_id = v_user;
        DELETE FROM dolab.tombstones WHERE user_id = v_user;  -- migration 0013
        DELETE FROM dolab.users WHERE id = v_user;
    ELSE
        RAISE EXCEPTION 'apply_deletion: unknown entity type' USING ERRCODE = 'invalid_parameter_value';
    END CASE;
    -- The photo files, queued in this transaction (notice #59): one statement for all of them.
    IF v_keys IS NOT NULL THEN
        INSERT INTO dolab.pending_file_deletions (key, attempts, next_try_at, created_at)
        SELECT k, 0, now() + interval '5 minutes', now() FROM unnest(v_keys) AS k
        ON CONFLICT DO NOTHING;
        RETURN QUERY SELECT unnest(v_keys);
    END IF;
    RETURN;
END
$fn$
"""

# Every existing synced row, numbered per user in the order it was made. Each statement below
# evaluates it again on the same locked tables, so all of them see the same numbers.
NUMBERED = """
WITH rows AS (
    SELECT 'items' AS t, id, user_id, added_at AS at FROM dolab.items
    UNION ALL SELECT 'item_photos', id, user_id, created_at FROM dolab.item_photos
    UNION ALL SELECT 'wear_logs', id, user_id, worn_on::timestamp AT TIME ZONE 'UTC' FROM dolab.wear_logs
), numbered AS (
    SELECT t, id, user_id, row_number() OVER (PARTITION BY user_id ORDER BY at, t, id) AS n FROM rows
)
"""


def _migration_0007():
    path = Path(__file__).with_name("0007_file_deletion_queue.py")
    spec = importlib.util.spec_from_file_location("dolab_migration_0007", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def upgrade() -> None:
    op.add_column("users", sa.Column("change_seq", sa.BigInteger(), server_default="0", nullable=False), schema=S)
    op.add_column("users", sa.Column("tombstone_floor", sa.BigInteger(), server_default="0", nullable=False), schema=S)
    for table in SYNCED:
        op.add_column(table, sa.Column("seq", sa.BigInteger(), server_default="0", nullable=False), schema=S)
    op.execute("LOCK TABLE dolab.users, dolab.items, dolab.item_photos, dolab.wear_logs IN SHARE ROW EXCLUSIVE MODE")
    for table in SYNCED:
        op.execute(f"{NUMBERED} UPDATE dolab.{table} x SET seq = numbered.n FROM numbered "
                   f"WHERE numbered.t = '{table}' AND numbered.id = x.id")
    op.execute(f"{NUMBERED} UPDATE dolab.users u SET change_seq = c.top "
               "FROM (SELECT user_id, max(n) AS top FROM numbered GROUP BY user_id) c WHERE c.user_id = u.id")
    for table in SYNCED:
        op.create_index(f"ix_{table}_user_seq", table, ["user_id", "seq"], schema=S)
    op.create_table(
        "tombstones",
        sa.Column("entity_type", sa.String(10), nullable=False),
        sa.Column("entity_id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("seq", sa.BigInteger(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("entity_type", "entity_id", name="pk_tombstones"),
        schema=S,
    )
    op.create_index("ix_tombstones_user_seq", "tombstones", ["user_id", "seq"], schema=S)
    op.execute("GRANT SELECT ON TABLE dolab.tombstones TO dolab_app")
    op.execute("GRANT INSERT, DELETE ON TABLE dolab.tombstones TO dolab_deleter")
    op.execute("GRANT SELECT (user_id) ON TABLE dolab.tombstones TO dolab_deleter")
    op.execute("GRANT SELECT (change_seq), UPDATE (change_seq) ON TABLE dolab.users TO dolab_deleter")
    op.execute("REVOKE UPDATE (updated_at) ON TABLE dolab.users FROM dolab_deleter")
    replace_deleter_function(op.execute, APPLY_DELETION, APPLY_SIGNATURE, ["dolab_app", "dolab_restorer"])


class NumbersInUse(RuntimeError):
    """The downgrade would hand change numbers out again."""


def downgrade() -> None:
    op.execute("LOCK TABLE dolab.users, dolab.tombstones IN ACCESS EXCLUSIVE MODE")
    used = op.get_bind().execute(sa.text("SELECT count(*) FROM dolab.users WHERE change_seq > 0")).scalar()
    if used:
        raise NumbersInUse(
            f"refusing to downgrade 0013: {used} accounts have change numbers. Numbering again from 1 "
            "would make a device holding a sync cursor miss changes. Fix forward instead.")
    replace_deleter_function(op.execute, _migration_0007().APPLY_DELETION, APPLY_SIGNATURE,
                             ["dolab_app", "dolab_restorer"])
    op.execute("GRANT UPDATE (updated_at) ON TABLE dolab.users TO dolab_deleter")
    op.execute("REVOKE SELECT (change_seq), UPDATE (change_seq) ON TABLE dolab.users FROM dolab_deleter")
    op.drop_index("ix_tombstones_user_seq", table_name="tombstones", schema=S)
    op.drop_table("tombstones", schema=S)
    for table in SYNCED:
        op.drop_index(f"ix_{table}_user_seq", table_name=table, schema=S)
        op.drop_column(table, "seq", schema=S)
    op.drop_column("users", "tombstone_floor", schema=S)
    op.drop_column("users", "change_seq", schema=S)
