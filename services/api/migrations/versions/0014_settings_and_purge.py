"""The settings' version and change records, and the purge of old deletion records
(docs/proposals/step-d-sync-contract.md, request D2b, decision D-Q4; plan 4.8.2; notice #100).

- users.settings_version (from 1) and users.settings_seq (the change number of the settings'
  last change; 0 until they change). settings_field_changes (user_id, version, field,
  changed_at): names only, removed with the account by ON DELETE CASCADE (run as the table's
  owner, so dolab_deleter needs nothing). dolab_app may read and add rows, never change them.
- dolab.purge_tombstones(dry_run) -> integer: deletes the deletion records older than 90 days
  (fixed here, not a parameter) and raises each user's tombstone_floor to the highest seq it
  deleted, so a cursor at or below it asks for a full sync. It locks the users' rows first, in
  id order (the lock order of every path), then deletes. One audit row with the count (not on a
  dry run). Owned by dolab_deleter, SECURITY DEFINER, search_path pinned; only dolab_reconciler
  may run it (python -m app.jobs.tombstones, not scheduled). dolab_deleter may now read
  tombstones.seq and deleted_at, and read and raise users.tombstone_floor.
- The downgrade refuses once any settings version was handed out above 1.
"""
import sqlalchemy as sa
from alembic import op

from dbtools.deleter_functions import replace_deleter_function

revision = "0014_settings_and_purge"
down_revision = "0013_sync_sequence"
branch_labels = None
depends_on = None

S = "dolab"
PURGE_SIGNATURE = "dolab.purge_tombstones(boolean)"

PURGE = r"""
CREATE OR REPLACE FUNCTION dolab.purge_tombstones(p_dry_run boolean)
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, dolab
AS $fn$
DECLARE
    v_cutoff timestamptz := now() - interval '90 days';
    v_count integer;
BEGIN
    IF p_dry_run IS NULL THEN
        RAISE EXCEPTION 'purge_tombstones: dry_run is required' USING ERRCODE = 'invalid_parameter_value';
    END IF;
    IF p_dry_run THEN
        SELECT count(*) INTO v_count FROM dolab.tombstones WHERE deleted_at < v_cutoff;
        RETURN v_count;
    END IF;
    -- The users' rows first, in id order: an account deletion locks its user, then deletes the
    -- user's records; locking the records first here could make the two wait for each other.
    PERFORM 1 FROM dolab.users u
        WHERE u.id IN (SELECT t.user_id FROM dolab.tombstones t WHERE t.deleted_at < v_cutoff)
        ORDER BY u.id FOR NO KEY UPDATE;
    WITH gone AS (
        DELETE FROM dolab.tombstones WHERE deleted_at < v_cutoff RETURNING user_id, seq
    ), top AS (
        SELECT user_id, max(seq) AS seq, count(*) AS n FROM gone GROUP BY user_id
    ), raised AS (
        UPDATE dolab.users u SET tombstone_floor = greatest(u.tombstone_floor, top.seq)
        FROM top WHERE u.id = top.user_id RETURNING top.n
    )
    SELECT coalesce(sum(n), 0) INTO v_count FROM raised;
    -- Records of an account deleted meanwhile were removed with it, so nothing is left behind.
    INSERT INTO dolab.audit_log (id, at, actor, action, outcome, counts)
    VALUES (gen_random_uuid()::text, now(), 'reconciler', 'sync.purge_tombstones', 'purged',
            json_build_object('purged', v_count));
    RETURN v_count;
END
$fn$
"""


def upgrade() -> None:
    op.add_column("users", sa.Column("settings_version", sa.BigInteger(), server_default="1", nullable=False), schema=S)
    op.add_column("users", sa.Column("settings_seq", sa.BigInteger(), server_default="0", nullable=False), schema=S)
    op.create_table(
        "settings_field_changes",
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("version", sa.BigInteger(), nullable=False),
        sa.Column("field", sa.String(40), nullable=False),
        sa.Column("changed_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], [f"{S}.users.id"], ondelete="CASCADE",
                                name="fk_settings_field_changes_user_id_users"),
        sa.PrimaryKeyConstraint("user_id", "version", "field", name="pk_settings_field_changes"),
        schema=S,
    )
    op.execute("GRANT SELECT, INSERT ON TABLE dolab.settings_field_changes TO dolab_app")
    op.execute("GRANT SELECT (seq, deleted_at) ON TABLE dolab.tombstones TO dolab_deleter")
    op.execute("GRANT SELECT (tombstone_floor), UPDATE (tombstone_floor) ON TABLE dolab.users TO dolab_deleter")
    replace_deleter_function(op.execute, PURGE, PURGE_SIGNATURE, ["dolab_reconciler"])


class VersionsInUse(RuntimeError):
    """The downgrade would hand settings versions out again."""


def downgrade() -> None:
    op.execute("LOCK TABLE dolab.users, dolab.settings_field_changes IN ACCESS EXCLUSIVE MODE")
    changed = op.get_bind().execute(sa.text("SELECT count(*) FROM dolab.users WHERE settings_version > 1")).scalar()
    if changed:
        raise VersionsInUse(
            f"refusing to downgrade 0014: {changed} accounts changed their settings under a version. "
            "Dropping the counters would hand the same versions out again. Fix forward instead.")
    op.execute(f"DROP FUNCTION {PURGE_SIGNATURE}")
    op.execute("REVOKE SELECT (tombstone_floor), UPDATE (tombstone_floor) ON TABLE dolab.users FROM dolab_deleter")
    op.execute("REVOKE SELECT (seq, deleted_at) ON TABLE dolab.tombstones FROM dolab_deleter")
    op.drop_table("settings_field_changes", schema=S)
    op.drop_column("users", "settings_seq", schema=S)
    op.drop_column("users", "settings_version", schema=S)
