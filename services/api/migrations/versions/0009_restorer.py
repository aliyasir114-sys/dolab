"""The restore reader's database role and its restoration-only function (notice #83, request R;
design docs/proposals/profile-deletion-ledger-v2.md, sections 5.2 and 6).

dolab_restorer (created by dbtools/bootstrap.sql; this migration gives it its rights):
- reads, column by column, only what the restore needs: the deletion intents of the restored
  database (including profile_version) and the identifiers it checks for closure (does a deleted
  entity exist again?);
- writes nothing itself: no INSERT, UPDATE or DELETE on any table, no membership of dolab_deleter
  or any other role;
- runs exactly three functions: dolab.apply_deletion (item, photo, user), dolab.apply_profile_deletion
  (a profile intent, with its version) and the new function below.

dolab.apply_restored_profile_deletion(user uuid) -> 'deleted' | 'absent': owned by dolab_deleter,
SECURITY DEFINER, fixed search_path, EXECUTE for dolab_restorer only. Used for a profile ledger
entry newer than the restore point minus 15 minutes: the entry says the profile was deleted after
the backup's snapshot window began, and the restored database may hold a version written before
that deletion, which no intent can compare against. It locks the user's row first (the lock order
of migration 0007), raises users.profile_version, and deletes the profile without comparing
versions. profiles_require_version and profile_version_raised_in are not touched: the function
runs as dolab_deleter, which that trigger does not check, and it raises the counter itself.
"""
from alembic import op

from dbtools.deleter_functions import replace_deleter_function

revision = "0009_restorer"
down_revision = "0008_profile_version"
branch_labels = None
depends_on = None

ROLE = "dolab_restorer"
SIGNATURE = "dolab.apply_restored_profile_deletion(uuid)"

APPLY_RESTORED_PROFILE_DELETION = r"""
CREATE OR REPLACE FUNCTION dolab.apply_restored_profile_deletion(p_user_id uuid)
RETURNS text
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, dolab
AS $fn$
DECLARE
    v_user text := p_user_id::text;
BEGIN
    IF p_user_id IS NULL THEN
        RAISE EXCEPTION 'apply_restored_profile_deletion: argument must not be null'
            USING ERRCODE = 'null_value_not_allowed';
    END IF;
    -- The user's row before any other lock, as on every path (migration 0007).
    PERFORM 1 FROM dolab.users WHERE id = v_user FOR UPDATE;
    IF NOT FOUND THEN
        RETURN 'absent';  -- the account is gone, and its profile with it
    END IF;
    UPDATE dolab.users SET profile_version = profile_version + 1 WHERE id = v_user;
    DELETE FROM dolab.profiles WHERE user_id = v_user;
    IF FOUND THEN
        RETURN 'deleted';
    END IF;
    RETURN 'absent';
END
$fn$;
"""

# Column reads for the restore: the intents it must resolve and the identifiers of the entities
# it checks after applying (closure).
READS = {
    "deletion_intents": ["entry_id", "entity_type", "entity_id", "user_id", "created_at", "profile_version"],
    "users": ["id"],
    "items": ["id"],
    "item_photos": ["id"],
    "profiles": ["user_id"],
}
EXISTING_FUNCTIONS = ("dolab.apply_deletion(text, uuid, uuid)", "dolab.apply_profile_deletion(uuid, bigint)")


def upgrade() -> None:
    for table, columns in READS.items():
        op.execute(f"GRANT SELECT ({', '.join(columns)}) ON TABLE dolab.{table} TO {ROLE}")
    replace_deleter_function(op.execute, APPLY_RESTORED_PROFILE_DELETION, SIGNATURE, [ROLE])
    # The existing functions belong to dolab_deleter, which alone may grant on them.
    op.execute("SET ROLE dolab_deleter")
    for signature in EXISTING_FUNCTIONS:
        op.execute(f"GRANT EXECUTE ON FUNCTION {signature} TO {ROLE}")
    op.execute("SET ROLE dolab_schema_owner")


def downgrade() -> None:
    op.execute("SET ROLE dolab_deleter")
    for signature in EXISTING_FUNCTIONS:
        op.execute(f"REVOKE EXECUTE ON FUNCTION {signature} FROM {ROLE}")
    op.execute(f"DROP FUNCTION {SIGNATURE}")
    op.execute("SET ROLE dolab_schema_owner")
    for table, columns in READS.items():
        op.execute(f"REVOKE SELECT ({', '.join(columns)}) ON TABLE dolab.{table} FROM {ROLE}")
