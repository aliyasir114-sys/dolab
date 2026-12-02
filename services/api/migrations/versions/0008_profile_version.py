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
- users.profile_version_raised_in (xid8, PostgreSQL only): the transaction that last raised the
  counter, stamped by a trigger on users. A trigger on profiles refuses a write by the API's role
  that did not raise the counter in its own transaction, so an older API instance during a rolling deploy cannot write unseen (reviews
  of #81). It takes no lock. What it guarantees and what it cannot see: the comment above it.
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
    UPDATE dolab.users SET profile_version = profile_version + 1 WHERE id = v_user;
    DELETE FROM dolab.profiles WHERE user_id = v_user;
    RETURN 'deleted';
END
$fn$;
"""


# Where a transaction raised a user's counter (fifth review of #81). A trigger on users stamps
# users.profile_version_raised_in with the transaction's id whenever an UPDATE raises
# profile_version, and keeps the previous stamp otherwise; whatever a writer puts in the column is
# overwritten, so only a real raise sets it. Operating roles may not lower the counter after a
# raise; otherwise the stamp could authorize a profile write under an already issued version.
# Administrative restore may lower it, with a new restore generation before serving traffic.
MARK_RAISE = r"""
CREATE FUNCTION dolab.users_mark_profile_version_raise()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, dolab
AS $fn$
BEGIN
    IF TG_OP = 'INSERT' THEN
        NEW.profile_version_raised_in := NULL;
    ELSIF current_user IN ('dolab_app', 'dolab_deleter')
          AND NEW.profile_version < OLD.profile_version THEN
        RAISE EXCEPTION 'profile version cannot decrease for an operating role'
            USING ERRCODE = 'check_violation';
    ELSIF NEW.profile_version > OLD.profile_version THEN
        NEW.profile_version_raised_in := pg_current_xact_id();
    ELSE
        NEW.profile_version_raised_in := OLD.profile_version_raised_in;
    END IF;
    RETURN NEW;
END
$fn$;
"""

# No profile write without a new version (reviews of #81). During a rolling deploy an older API
# instance still writes profiles without base_version and without touching the counters, so a new
# client's stale save could overwrite its write unseen. This trigger refuses such a write.
#
# What it guarantees, for every profile write as dolab_app (the API's role):
# - INSERT or UPDATE: the row's version is the user's counter, is above 0 and above the row's
#   previous version, and this same transaction raised that counter (users.
#   profile_version_raised_in, stamped by the trigger above; writing another column of the user's
#   row does not count). So every accepted write comes with a new version, and any version handed
#   out before it gets 409. Refused: an older instance's write (version left at 0 or unchanged,
#   counter untouched), and a direct SQL write that stamps the counter's current value without
#   raising it, even if it wrote the user's row for another reason.
# - DELETE: refused; the current API deletes only through apply_profile_deletion, which runs as
#   dolab_deleter and raises the counter itself (as does the account deletion).
# What it cannot see: whether the writer compared base_version with the counter before raising it
#   (the conditional UPDATE of app/profile_version.take_if_unchanged). A writer that raises the
#   counter blindly still makes every earlier version stale, so nothing changes under a version
#   a client holds; it may only overwrite a write it never looked at, which is the API's contract
#   to prevent, kept by its code and tests.
# Writes by other roles are not checked: the deleter's functions keep their own rules, and an
#   administrator's maintenance (a restore) is not an API instance.
# It refuses rather than raising the counter for the writer: raising it would lock the user's row
# while the profile row is already locked, the reverse of the order every other path takes (users
# first, migration 0007), and an older write could deadlock with a current PUT (third review of
# #81). Reading the user's row takes no lock. An older instance's profile write fails during the
# deploy, and nothing else of its work does: deploys drain older instances (services/api/README.md).
# Not SECURITY DEFINER: it checks the role writing the row (current_user).
REQUIRE_VERSION = r"""
CREATE FUNCTION dolab.profiles_require_version()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, dolab
AS $fn$
DECLARE
    v_current bigint;
    v_raised_here boolean;
BEGIN
    IF current_user <> 'dolab_app' THEN
        RETURN CASE WHEN TG_OP = 'DELETE' THEN OLD ELSE NEW END;  -- not the API: see above
    END IF;
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'profile deletion without a version: use dolab.apply_profile_deletion'
            USING ERRCODE = 'object_not_in_prerequisite_state';
    END IF;
    SELECT u.profile_version, u.profile_version_raised_in = pg_current_xact_id()
      INTO v_current, v_raised_here
      FROM dolab.users u WHERE u.id = NEW.user_id;
    IF NEW.version = 0 OR NEW.version IS DISTINCT FROM v_current
       OR (TG_OP = 'UPDATE' AND NEW.version <= OLD.version) THEN
        RAISE EXCEPTION 'profile write without a version (an API instance older than migration 0008?)'
            USING ERRCODE = 'object_not_in_prerequisite_state';
    END IF;
    IF v_raised_here IS NOT TRUE THEN
        RAISE EXCEPTION 'profile write without a version: the counter was not raised in this transaction'
            USING ERRCODE = 'object_not_in_prerequisite_state';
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
    op.execute("ALTER TABLE dolab.users ADD COLUMN profile_version_raised_in xid8")
    op.execute(MARK_RAISE)
    op.execute("CREATE TRIGGER users_mark_profile_version_raise BEFORE INSERT OR UPDATE ON dolab.users "
               "FOR EACH ROW EXECUTE FUNCTION dolab.users_mark_profile_version_raise()")
    op.execute(REQUIRE_VERSION)  # owned by dolab_schema_owner; no EXECUTE for PUBLIC (default privileges)
    op.execute("CREATE TRIGGER profiles_require_version BEFORE INSERT OR UPDATE OR DELETE ON dolab.profiles "
               "FOR EACH ROW EXECUTE FUNCTION dolab.profiles_require_version()")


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
    op.execute("DROP TRIGGER profiles_require_version ON dolab.profiles")
    op.execute("DROP FUNCTION dolab.profiles_require_version()")
    op.execute("DROP TRIGGER users_mark_profile_version_raise ON dolab.users")
    op.execute("DROP FUNCTION dolab.users_mark_profile_version_raise()")
    op.drop_column("users", "profile_version_raised_in", schema=S)
    op.execute(f"DROP FUNCTION {SIGNATURE}")
    op.execute("REVOKE SELECT (version) ON TABLE dolab.profiles FROM dolab_deleter")
    op.execute("REVOKE SELECT (profile_version), UPDATE (profile_version) ON TABLE dolab.users FROM dolab_deleter")
    op.drop_index("ix_deletion_intents_user_id", table_name="deletion_intents", schema=S)
    op.drop_constraint("ck_deletion_intents_profile_version", "deletion_intents", type_="check", schema=S)
    op.drop_column("deletion_intents", "confirmed_at", schema=S)
    op.drop_column("deletion_intents", "profile_version", schema=S)
    op.drop_column("profiles", "version", schema=S)
    op.drop_column("users", "profile_version", schema=S)
