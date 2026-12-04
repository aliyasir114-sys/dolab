"""Alert on stuck profile deletion intents; never purge them silently (notice #91, option C).

Design: docs/proposals/profile-deletion-ledger-v2.md, sections 3 and 6 (a confirmed profile
intent the reconciliation cannot complete must fail the run and alert, not wait for the 31-day
purge). Ali chose option C (2026-12-04): no new read privilege on deletion_intents, so the job
cannot tell a confirmed intent from an unconfirmed one; it alerts on every profile intent older
than a threshold that no valid entry settled in the same run.

- dolab.reconcile_stuck_profile_intents(p_older_than interval): SECURITY DEFINER, owned by
  dolab_deleter, search_path pinned, no EXECUTE for PUBLIC, EXECUTE for dolab_reconciler only.
  It reads entry_id, entity_type and created_at, which dolab_deleter may already read, and returns
  the entry id and the creation time of each profile intent older than p_older_than. Nothing else
  (no user or entity id), and it changes nothing.
- dolab.reconcile_purge_intents (0006) is replaced so that it never removes a profile intent.
  Such an intent stays, and keeps alerting, until the deletion is completed or a person settles
  it (services/api/README.md). Migration 0006 itself is not changed.

Downgrade: drops the new function and puts back 0006's purge exactly.
"""

import importlib.util
from pathlib import Path

from alembic import op

from dbtools.deleter_functions import replace_deleter_function

revision = "0011_stuck_profile_intents"
down_revision = "0010_profile_deletion_ledger"
branch_labels = None
depends_on = None

STUCK = r"""
CREATE OR REPLACE FUNCTION dolab.reconcile_stuck_profile_intents(p_older_than interval)
RETURNS TABLE (entry_id text, created_at timestamptz)
LANGUAGE plpgsql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, dolab
AS $fn$
BEGIN
    IF p_older_than IS NULL OR p_older_than < interval '0' THEN
        RAISE EXCEPTION 'reconcile_stuck_profile_intents: a non-negative age is required'
            USING ERRCODE = 'invalid_parameter_value';
    END IF;
    RETURN QUERY
        SELECT d.entry_id::text, d.created_at
          FROM dolab.deletion_intents d
         WHERE d.entity_type = 'profile' AND d.created_at < now() - p_older_than
         ORDER BY d.created_at;
END
$fn$
"""
STUCK_SIGNATURE = "dolab.reconcile_stuck_profile_intents(interval)"

PURGE = r"""
CREATE OR REPLACE FUNCTION dolab.reconcile_purge_intents(p_dry_run boolean)
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, dolab
AS $fn$
DECLARE
    v_count integer;
BEGIN
    IF p_dry_run IS NULL THEN
        RAISE EXCEPTION 'reconcile_purge_intents: dry_run is required' USING ERRCODE = 'invalid_parameter_value';
    END IF;
    -- A profile intent is never purged (migration 0011): it alerts until it is settled.
    IF p_dry_run THEN
        SELECT count(*) INTO v_count FROM dolab.deletion_intents
        WHERE created_at < now() - interval '31 days' AND entity_type <> 'profile';
        RETURN v_count;
    END IF;
    DELETE FROM dolab.deletion_intents WHERE created_at < now() - interval '31 days' AND entity_type <> 'profile';
    GET DIAGNOSTICS v_count = ROW_COUNT;
    INSERT INTO dolab.audit_log (id, at, actor, action, outcome, counts)
    VALUES (gen_random_uuid()::text, now(), 'reconciler', 'reconcile.purge_intents', 'purged',
            json_build_object('purged', v_count));
    RETURN v_count;
END
$fn$
"""
PURGE_SIGNATURE = "dolab.reconcile_purge_intents(boolean)"


def _migration_0006():
    path = Path(__file__).with_name("0006_reconcile_purge.py")
    spec = importlib.util.spec_from_file_location("migration_0006", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def upgrade() -> None:
    replace_deleter_function(op.execute, STUCK, STUCK_SIGNATURE, ["dolab_reconciler"])
    replace_deleter_function(op.execute, PURGE, PURGE_SIGNATURE, ["dolab_reconciler"])


def downgrade() -> None:
    replace_deleter_function(op.execute, _migration_0006().PURGE, PURGE_SIGNATURE, ["dolab_reconciler"])
    op.execute(f"DROP FUNCTION {STUCK_SIGNATURE}")
