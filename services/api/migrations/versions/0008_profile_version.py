"""The profile's durable version and its deletion function (notice #79, request B; design
docs/proposals/profile-deletion-ledger-v2.md, sections 3 and 4).

- users.profile_version: raised by every accepted profile write, every profile deletion intent
  and every actual profile deletion; kept when the profile row is gone. The API shows it with the
  restore generation as "<generation>.<counter>". A write carries the version it was based on
  and is refused with 409 when it has changed (a conditional UPDATE, READ COMMITTED).
- profiles.version: users.profile_version at the write that made the row.
- deletion_intents.profile_version and confirmed_at, and the index on (user_id, entity_type):
  for profile intents, used from the ledger v2 writer on (request C). A check constraint makes
  profile_version present for a profile intent and absent for any other.
- dolab.apply_profile_deletion(user uuid, intent version bigint) -> 'deleted' | 'absent' |
  'superseded', owned by dolab_deleter, EXECUTE for dolab_app. It locks the user's row FOR UPDATE
  first (the lock order of migration 0007), then deletes the profile only if the row was written
  at or before the intent's version, and raises users.profile_version when it deletes (or finds
  no profile). A row written after the intent is left alone: that write replaced the whole
  profile, so nothing of the old measurements remains. The reconciliation function will call it
  from request C.
- dolab_deleter may now read and raise users.profile_version and read profiles.version, nothing
  more (dbtools/expected_acl.py lists the same privileges).
- The downgrade refuses once any version has been handed out (review of #81).
"""
import sqlalchemy as sa
from alembic import op

from dbtools.deleter_functions import replace_deleter_function

revision = "0008_profile_version"
down_revision = "0007_file_deletion_queue"
branch_labels = None
depends_on = None

S = "dolab"
SIGNATURE = "dolab.apply_profile_deletion(uuid, bigint)"

APPLY_PROFILE_DELETION = r"""
CREATE OR REPLACE FUNCTION dolab.apply_profile_deletion(p_user_id uuid, p_intent_version bigint)
RETURNS text
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, dolab
AS $fn$
DECLARE
    v_user text := p_user_id::text;
    v_row_version bigint;
BEGIN
    IF p_user_id IS NULL OR p_intent_version IS NULL THEN
        RAISE EXCEPTION 'apply_profile_deletion: arguments must not be null' USING ERRCODE = 'null_value_not_allowed';
    END IF;
    -- The user's row before any other lock, as on every path (migration 0007).
    PERFORM 1 FROM dolab.users WHERE id = v_user FOR UPDATE;
    IF NOT FOUND THEN
        RETURN 'absent';  -- the account is gone, and its profile with it
    END IF;
    SELECT version INTO v_row_version FROM dolab.profiles WHERE user_id = v_user;
    IF NOT FOUND THEN
        UPDATE dolab.users SET profile_version = profile_version + 1 WHERE id = v_user;
        RETURN 'absent';
    END IF;
    IF v_row_version > p_intent_version THEN
        -- Written after the deletion was asked for: that write replaced the whole profile.
        RETURN 'superseded';
    END IF;
    DELETE FROM dolab.profiles WHERE user_id = v_user;
    UPDATE dolab.users SET profile_version = profile_version + 1 WHERE id = v_user;
    RETURN 'deleted';
END
$fn$;
"""


def upgrade() -> None:
    op.add_column("users", sa.Column("profile_version", sa.BigInteger(), server_default="0", nullable=False), schema=S)
    op.add_column("profiles", sa.Column("version", sa.BigInteger(), server_default="0", nullable=False), schema=S)
    op.add_column("deletion_intents", sa.Column("profile_version", sa.BigInteger(), nullable=True), schema=S)
    op.add_column("deletion_intents", sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True), schema=S)
    op.create_check_constraint(
        "ck_deletion_intents_profile_version", "deletion_intents",
        "(entity_type = 'profile') = (profile_version IS NOT NULL)", schema=S,
    )
    op.create_index("ix_deletion_intents_user_id", "deletion_intents", ["user_id", "entity_type"], schema=S)
    op.execute("GRANT SELECT (profile_version), UPDATE (profile_version) ON TABLE dolab.users TO dolab_deleter")
    op.execute("GRANT SELECT (version) ON TABLE dolab.profiles TO dolab_deleter")
    replace_deleter_function(op.execute, APPLY_PROFILE_DELETION, SIGNATURE, ["dolab_app"])


class VersionsInUse(RuntimeError):
    """The downgrade would drop profile versions already handed out."""


def downgrade() -> None:
    # Never drop the counters once versions have been handed out (review of #81): upgrading again
    # would start them from 0 and hand out the same versions a second time, so a client's old
    # version would match again and a stale write would be accepted. The restore generation that
    # would make it safe is not in place yet (deploy gate, step H). Refuse, and leave everything
    # as it is. The tables are locked first, in this migration's transaction, so no version is
    # handed out between the check and the drop (as 0007 does for its queue).
    op.execute("LOCK TABLE dolab.users, dolab.profiles, dolab.deletion_intents IN ACCESS EXCLUSIVE MODE")
    in_use = op.get_bind().execute(sa.text(
        "SELECT (SELECT count(*) FROM dolab.users WHERE profile_version <> 0)"
        " + (SELECT count(*) FROM dolab.profiles WHERE version <> 0)"
        " + (SELECT count(*) FROM dolab.deletion_intents WHERE entity_type = 'profile')")).scalar()
    if in_use:
        raise VersionsInUse(
            f"refusing to downgrade 0008: {in_use} profile versions or profile intents are in use. "
            "Dropping them would hand the same versions out again after an upgrade. Fix forward instead.")
    # The schema owner (Alembic's role) may drop any object in its schema.
    op.execute(f"DROP FUNCTION {SIGNATURE}")
    op.execute("REVOKE SELECT (version) ON TABLE dolab.profiles FROM dolab_deleter")
    op.execute("REVOKE SELECT (profile_version), UPDATE (profile_version) ON TABLE dolab.users FROM dolab_deleter")
    op.drop_index("ix_deletion_intents_user_id", table_name="deletion_intents", schema=S)
    op.drop_constraint("ck_deletion_intents_profile_version", "deletion_intents", type_="check", schema=S)
    op.drop_column("deletion_intents", "confirmed_at", schema=S)
    op.drop_column("deletion_intents", "profile_version", schema=S)
    op.drop_column("profiles", "version", schema=S)
    op.drop_column("users", "profile_version", schema=S)
