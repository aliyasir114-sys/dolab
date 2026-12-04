"""Profile deletion through the ledger: reconcile_apply completes a profile entry (notice #86,
request C; design docs/proposals/profile-deletion-ledger-v2.md, sections 4 and 5.1; notice #79).

- dolab.reconcile_apply(entry, type, entity, user, dry_run) now accepts the type 'profile'. It
  finds the intent as before (all four fields, at most 30 days old), reads the version the intent
  is bound to (deletion_intents.profile_version) and calls dolab.apply_profile_deletion with it,
  under the same user lock. Outcomes for a profile: 'deleted', 'superseded' (the profile was
  written after the deletion was asked for, so it is left alone), 'absent' (no profile or no
  account; the version is raised, the intent removed), 'already_done' (an entry completed before),
  'no_intent', 'owner_mismatch' (entity_id is not the user_id) and, on a dry run, 'would_delete',
  'superseded' or 'absent' without changing anything. Deleted and superseded are recorded in
  reconciled_entries and in the audit log (outcome 'superseded' is only there: the run record has
  no counter for it). The other types behave exactly as in 0005. The window stays 30 days; the
  purge (0006) stays 31 days.
- Two column privileges, both listed in the design (section 3) and approved by Ali (notice #86,
  2026-12-03): dolab_deleter, the owner of the function, may read
  deletion_intents.profile_version; dolab_app may update deletion_intents.confirmed_at, and no
  other column of that table, to mark an intent's ledger entry as confirmed (DELETE
  /me/profile, step 4). No other role or membership changes; dbtools/expected_acl.py lists the
  same.

The function keeps its signature, so EXECUTE for dolab_reconciler stays as it was. The downgrade
puts back the function of 0005 and revokes both column privileges.
"""
import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic import op

from dbtools.deleter_functions import replace_deleter_function

revision = "0010_profile_deletion_ledger"
down_revision = "0009_restorer"
branch_labels = None
depends_on = None

SIGNATURE = "dolab.reconcile_apply(uuid, text, uuid, uuid, boolean)"

RECONCILE_APPLY = r"""
CREATE OR REPLACE FUNCTION dolab.reconcile_apply(
    p_entry_id uuid, p_entity_type text, p_entity_id uuid, p_user_id uuid, p_dry_run boolean)
RETURNS text
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, dolab
AS $fn$
DECLARE
    v_entry text := p_entry_id::text;
    v_entity text := p_entity_id::text;
    v_user text := p_user_id::text;
    v_owner text;
    v_intent_version bigint;
    v_row_version bigint;
    v_outcome text;
BEGIN
    IF p_entry_id IS NULL OR p_entity_id IS NULL OR p_user_id IS NULL OR p_dry_run IS NULL THEN
        RAISE EXCEPTION 'reconcile_apply: arguments must not be null' USING ERRCODE = 'null_value_not_allowed';
    END IF;
    IF p_entity_type IS NULL OR p_entity_type NOT IN ('item', 'photo', 'user', 'profile') THEN
        RAISE EXCEPTION 'reconcile_apply: unknown entity type' USING ERRCODE = 'invalid_parameter_value';
    END IF;

    -- 1. Done before.
    IF EXISTS (SELECT 1 FROM dolab.reconciled_entries r WHERE r.entry_id = v_entry) THEN
        RETURN 'already_done';
    END IF;

    -- 2. An intent the server recorded, matching all four fields, at most 30 days old. A profile
    --    intent also carries the version its deletion is bound to.
    SELECT d.profile_version INTO v_intent_version
      FROM dolab.deletion_intents d
     WHERE d.entry_id = v_entry AND d.entity_type = p_entity_type
       AND d.entity_id = v_entity AND d.user_id = v_user
       AND d.created_at > now() - interval '30 days';
    IF NOT FOUND THEN
        RETURN 'no_intent';
    END IF;

    -- 3. The user's row first, the same order as every other write on the user's data.
    PERFORM 1 FROM dolab.users u WHERE u.id = v_user FOR UPDATE;

    -- 4. The entity, and its owner. A profile is identified by its owner: no account, no profile.
    CASE p_entity_type
    WHEN 'item' THEN SELECT i.user_id INTO v_owner FROM dolab.items i WHERE i.id = v_entity;
    WHEN 'photo' THEN SELECT p.user_id INTO v_owner FROM dolab.item_photos p WHERE p.id = v_entity;
    ELSE SELECT u.id INTO v_owner FROM dolab.users u WHERE u.id = v_entity;
    END CASE;
    IF NOT FOUND THEN
        IF NOT p_dry_run THEN
            DELETE FROM dolab.deletion_intents WHERE entry_id = v_entry;
            IF p_entity_type = 'profile' THEN
                -- Recorded, so a second run says already_done (design, section 5.1; review of #90).
                -- Other types keep 0005's behaviour.
                INSERT INTO dolab.reconciled_entries (entry_id, reconciled_at) VALUES (v_entry, now());
                INSERT INTO dolab.audit_log (id, at, actor, action, entry_id, entity_type, outcome)
                VALUES (gen_random_uuid()::text, now(), 'reconciler', 'reconcile.entry', v_entry, p_entity_type,
                        'absent');
            END IF;
        END IF;
        RETURN 'absent';
    END IF;

    -- 5. It belongs to that user (an account, and a profile, are their own owner).
    IF v_owner <> v_user OR (p_entity_type IN ('user', 'profile') AND v_entity <> v_user) THEN
        IF NOT p_dry_run THEN
            INSERT INTO dolab.audit_log (id, at, actor, action, entry_id, entity_type, outcome)
            VALUES (gen_random_uuid()::text, now(), 'reconciler', 'reconcile.entry', v_entry, p_entity_type,
                    'owner_mismatch');
        END IF;
        RETURN 'owner_mismatch';
    END IF;

    -- 6. A dry run changes nothing.
    IF p_dry_run THEN
        IF p_entity_type = 'profile' THEN
            SELECT p.version INTO v_row_version FROM dolab.profiles p WHERE p.user_id = v_user;
            IF NOT FOUND THEN
                RETURN 'absent';
            ELSIF v_row_version > v_intent_version THEN
                RETURN 'superseded';
            END IF;
        END IF;
        RETURN 'would_delete';
    END IF;

    -- 7a. A profile: the deletion function of 0008, bound to the intent's version.
    IF p_entity_type = 'profile' THEN
        v_outcome := dolab.apply_profile_deletion(p_user_id, v_intent_version);
        DELETE FROM dolab.deletion_intents WHERE entry_id = v_entry;
        -- Every outcome is recorded, 'absent' included: a second run says already_done.
        INSERT INTO dolab.reconciled_entries (entry_id, reconciled_at) VALUES (v_entry, now());
        INSERT INTO dolab.audit_log (id, at, actor, action, entry_id, entity_type, outcome)
        VALUES (gen_random_uuid()::text, now(), 'reconciler', 'reconcile.entry', v_entry, p_entity_type,
                v_outcome);
        RETURN v_outcome;
    END IF;

    -- 7b. The one deletion logic. Photo files are left for the orphan job (no queue yet).
    PERFORM dolab.apply_deletion(p_entity_type, p_entity_id, p_user_id);
    DELETE FROM dolab.deletion_intents WHERE entry_id = v_entry;
    INSERT INTO dolab.reconciled_entries (entry_id, reconciled_at) VALUES (v_entry, now());
    INSERT INTO dolab.audit_log (id, at, actor, action, entry_id, entity_type, outcome)
    VALUES (gen_random_uuid()::text, now(), 'reconciler', 'reconcile.entry', v_entry, p_entity_type, 'deleted');
    RETURN 'deleted';
END
$fn$
"""


def _migration_0005():
    path = Path(__file__).with_name("0005_deleter_functions.py")
    spec = importlib.util.spec_from_file_location("dolab_migration_0005_for_0010", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def upgrade() -> None:
    op.execute("SET ROLE dolab_schema_owner")
    op.execute("GRANT SELECT (profile_version) ON TABLE dolab.deletion_intents TO dolab_deleter")
    op.execute("GRANT UPDATE (confirmed_at) ON TABLE dolab.deletion_intents TO dolab_app")
    replace_deleter_function(op.execute, RECONCILE_APPLY, SIGNATURE, ["dolab_reconciler"])


class ProfileDeletionsPending(RuntimeError):
    """The downgrade would leave confirmed profile deletions that nothing would complete."""


def downgrade() -> None:
    # Fix forward (reviews of #90). Two things refuse the downgrade, checked under locks taken in
    # this migration's transaction (as 0008 does), so nothing changes between the check and the change:
    # - A profile intent, confirmed or not: its entry may be in the ledger (even unconfirmed, if
    #   the server stopped before confirming), and the reconcile_apply of 0005 does not know
    #   'profile', so nothing would complete it and the profile would stay.
    # - Any account whose profile version is above 0: a completed profile deletion removes its
    #   intent but leaves its v2 entry in the ledger for 31 days, which the database cannot see.
    #   After a downgrade, the reconciliation (0005's function, or the job of before request C)
    #   would fail on every such entry. Only an account that never saved or deleted a profile has
    #   no profile entry; every DELETE /me/profile raises the counter first.
    # On a database with no such account and no profile intent (a fresh one), the downgrade runs.
    op.execute("LOCK TABLE dolab.users, dolab.deletion_intents IN SHARE ROW EXCLUSIVE MODE")
    pending = op.get_bind().execute(sa.text(
        "SELECT count(*) FROM dolab.deletion_intents WHERE entity_type = 'profile'")).scalar()
    if pending:
        raise ProfileDeletionsPending(
            f"refusing to downgrade 0010: {pending} profile deletions are not complete; fix forward")
    versioned = op.get_bind().execute(sa.text(
        "SELECT count(*) FROM dolab.users WHERE profile_version > 0")).scalar()
    if versioned:
        raise ProfileDeletionsPending(
            f"refusing to downgrade 0010: {versioned} accounts have profile versions, so the ledger may hold "
            "v2 profile entries that the reconciliation before 0010 cannot read; fix forward")
    replace_deleter_function(op.execute, _migration_0005().RECONCILE_APPLY, SIGNATURE, ["dolab_reconciler"])
    op.execute("SET ROLE dolab_schema_owner")
    op.execute("REVOKE UPDATE (confirmed_at) ON TABLE dolab.deletion_intents FROM dolab_app")
    op.execute("REVOKE SELECT (profile_version) ON TABLE dolab.deletion_intents FROM dolab_deleter")
