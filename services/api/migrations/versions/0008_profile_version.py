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
- A trigger on profiles raises the version on any write that did not take it itself, so an older
  API instance during a rolling deploy cannot write unseen (review of #81).
- The downgrade refuses once any account exists (reviews of #81).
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
    DELETE FROM dolab.profiles WHERE user_id = v_user;  -- profiles_keep_version raises the version
    RETURN 'deleted';
END
$fn$;
"""


# Every write to a profile row raises the version, whichever server version made it (review of
# #81): during a rolling deploy an older API instance still writes profiles without base_version
# and without touching the counters. A write that did not take the current version itself (an
# INSERT at 0 or below the user's counter, an UPDATE that left version as it was) raises the
# user's counter here and stamps the row with it, and every DELETE raises it. So a new client's
# version from before that write no longer matches, and its save gets 409 instead of overwriting
# it. The current API's own writes take the version first (conditional UPDATE), so this changes
# nothing for them. Not SECURITY DEFINER: it runs as the role writing the profile (dolab_app, or
# dolab_deleter inside apply_deletion and apply_profile_deletion), which may raise the counter.
KEEP_VERSION = r"""
CREATE FUNCTION dolab.profiles_keep_version()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, dolab
AS $fn$
DECLARE
    v_current bigint;
BEGIN
    IF TG_OP = 'DELETE' THEN
        UPDATE dolab.users SET profile_version = profile_version + 1 WHERE id = OLD.user_id;
        RETURN OLD;
    END IF;
    SELECT profile_version INTO v_current FROM dolab.users WHERE id = NEW.user_id;
    IF (TG_OP = 'INSERT' AND (NEW.version = 0 OR NEW.version <> v_current))
       OR (TG_OP = 'UPDATE' AND NEW.version = OLD.version) THEN
        UPDATE dolab.users SET profile_version = profile_version + 1 WHERE id = NEW.user_id
            RETURNING profile_version INTO v_current;
        NEW.version := v_current;
    END IF;
    RETURN NEW;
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
    op.execute(KEEP_VERSION)  # owned by dolab_schema_owner; no EXECUTE for PUBLIC (default privileges)
    op.execute("CREATE TRIGGER profiles_keep_version BEFORE INSERT OR UPDATE ON dolab.profiles "
               "FOR EACH ROW EXECUTE FUNCTION dolab.profiles_keep_version()")
    op.execute("CREATE TRIGGER profiles_keep_version_on_delete AFTER DELETE ON dolab.profiles "
               "FOR EACH ROW EXECUTE FUNCTION dolab.profiles_keep_version()")


class VersionsInUse(RuntimeError):
    """The downgrade would drop profile versions already handed out."""


def downgrade() -> None:
    # Never drop the counters once any account exists (reviews of #81): every account may have
    # been handed a version, even "0.0" by a GET with no write. Upgrading again would start the
    # counters from 0 and hand the same versions out a second time, while an older server may have
    # written profiles in between, so a client's old version would match a different profile and
    # a stale write would be accepted. The restore generation that would make it safe is not in
    # place yet (deploy gate, step H). Refuse, and leave everything as it is: fix forward. The
    # tables are locked first, in this migration's transaction, so no account or version appears
    # between the check and the drop (as 0007 does for its queue).
    op.execute("LOCK TABLE dolab.users, dolab.profiles, dolab.deletion_intents IN ACCESS EXCLUSIVE MODE")
    accounts = op.get_bind().execute(sa.text("SELECT count(*) FROM dolab.users")).scalar()
    if accounts:
        raise VersionsInUse(
            f"refusing to downgrade 0008: {accounts} accounts may hold profile versions. Dropping the "
            "counters would hand the same versions out again after an upgrade. Fix forward instead.")
    # The schema owner (Alembic's role) may drop any object in its schema.
    op.execute("DROP TRIGGER profiles_keep_version_on_delete ON dolab.profiles")
    op.execute("DROP TRIGGER profiles_keep_version ON dolab.profiles")
    op.execute("DROP FUNCTION dolab.profiles_keep_version()")
    op.execute(f"DROP FUNCTION {SIGNATURE}")
    op.execute("REVOKE SELECT (version) ON TABLE dolab.profiles FROM dolab_deleter")
    op.execute("REVOKE SELECT (profile_version), UPDATE (profile_version) ON TABLE dolab.users FROM dolab_deleter")
    op.drop_index("ix_deletion_intents_user_id", table_name="deletion_intents", schema=S)
    op.drop_constraint("ck_deletion_intents_profile_version", "deletion_intents", type_="check", schema=S)
    op.drop_column("deletion_intents", "confirmed_at", schema=S)
    op.drop_column("deletion_intents", "profile_version", schema=S)
    op.drop_column("profiles", "version", schema=S)
    op.drop_column("users", "profile_version", schema=S)
