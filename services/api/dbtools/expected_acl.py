"""Every privilege DOLAB expects in PostgreSQL. The tests compare the database against this list
and fail on anything extra (plan 4.10.1د, DB13–DB23). Change it only together with the
migration or bootstrap.sql that changes the database.
"""

SCHEMA = "dolab"
OWNER = "dolab_schema_owner"
DELETER = "dolab_deleter"
DEPLOY = "dolab_deploy"
APP = "dolab_app"
RECONCILER = "dolab_reconciler"
FILE_CLEANER = "dolab_file_cleaner"
RESTORER = "dolab_restorer"

DOLAB_ROLES = (OWNER, DELETER, DEPLOY, APP, RECONCILER, FILE_CLEANER, RESTORER)
LOGIN_ROLES = (DEPLOY, APP, RECONCILER, FILE_CLEANER, RESTORER)
OPERATING_ROLES = (APP, RECONCILER, FILE_CLEANER, DELETER, RESTORER)

# Role attributes: (can_login, inherit, connection_limit).
ROLE_ATTRIBUTES = {
    OWNER: (False, False, -1),
    DELETER: (False, False, -1),
    DEPLOY: (True, False, -1),
    APP: (True, False, -1),
    RECONCILER: (True, False, 2),
    FILE_CLEANER: (True, False, 2),
    RESTORER: (True, False, 2),  # request R (notice #83): never a member of any role
}

# Memberships between DOLAB roles: (granted role, member) -> (inherit, set, admin).
MEMBERSHIPS = {
    (OWNER, DEPLOY): (False, True, False),
    (DELETER, DEPLOY): (False, True, False),
}

# Privileges on the dolab schema (grantee -> privilege letters). PUBLIC gets nothing.
SCHEMA_ACL = {
    OWNER: {"USAGE", "CREATE"},
    APP: {"USAGE"},
    RECONCILER: {"USAGE"},
    FILE_CLEANER: {"USAGE"},
    DELETER: {"USAGE"},
    RESTORER: {"USAGE"},
}

# Table privileges, from migrations 0002 to 0005. Tables not listed here fail the inventory test
# until someone decides who may use them. dolab_deleter's DELETE and INSERT come from 0005; its
# SELECT is per column (COLUMNS below), so it has no table-wide SELECT.
_FULL = {"SELECT", "INSERT", "UPDATE", "DELETE"}
_APPEND = {"SELECT", "INSERT", "DELETE"}
_DEL = {"DELETE"}
TABLES = {
    "users": {APP: _FULL, DELETER: _DEL},
    "refresh_tokens": {APP: _FULL, DELETER: _DEL},
    "password_reset_tokens": {APP: _FULL, DELETER: _DEL},
    "profiles": {APP: _FULL, DELETER: _DEL},
    "items": {APP: _FULL, DELETER: _DEL},
    "item_photos": {APP: _APPEND, DELETER: _DEL},
    "item_status_changes": {APP: _APPEND, DELETER: _DEL},
    "wear_logs": {APP: _APPEND, DELETER: _DEL},
    "donations": {APP: _APPEND, DELETER: _DEL},
    "donation_items": {APP: _APPEND, DELETER: _DEL},
    # Migration 0003: counted, recorded, cleared and purged; never edited.
    "rate_limit_events": {APP: _APPEND},
    # Migration 0004: recorded, looked up and removed; never edited.
    "deletion_intents": {APP: _APPEND, DELETER: _DEL},
    # Migration 0007 (notice #59): queued by apply_deletion, removed by the API once it deleted the
    # file (SELECT on key only, in COLUMNS), claimed and rescheduled by the queue job.
    "pending_file_deletions": {APP: _DEL, DELETER: {"INSERT"}, FILE_CLEANER: {"SELECT", "DELETE"}},
    # Migration 0005: written by the deleter functions only; no operating role reads them.
    "reconciled_entries": {DELETER: {"INSERT"}},
    "audit_log": {DELETER: {"INSERT"}},
    # Migration 0012 (notice #100, step D1): added by the API with each item write, never changed;
    # removed with the item by the foreign key's cascade, which runs as the table's owner.
    "item_field_changes": {APP: {"SELECT", "INSERT"}},
    # Migration 0013 (step D2a): written by apply_deletion only, read by the API's sync.
    "tombstones": {APP: {"SELECT"}, DELETER: {"INSERT", "DELETE"}},
    # Migration 0014 (step D2b): added by the API with each settings write; go with the account.
    "settings_field_changes": {APP: {"SELECT", "INSERT"}},
    # Migration 0015 (step D3): saved with a keyed write, dropped when expired; go with the account.
    "idempotency_keys": {APP: _APPEND},
    # Migration 0017 (phase 3): outfits turned down in the stylist; go with the account.
    "outfit_dismissals": {APP: _APPEND},
    # Migration 0018 (phase 4): market listings move through their steps and are never deleted by
    # the API; their steps are only added. Both go with the item or the account.
    "listings": {APP: {"SELECT", "INSERT", "UPDATE"}},
    "listing_reviews": {APP: {"SELECT", "INSERT"}},
    # Migration 0019 (phase 4d): conversations about a listing; their counts and read marks change,
    # their messages are only added. Both go with either account, never deleted by the API.
    "conversations": {APP: {"SELECT", "INSERT", "UPDATE"}},
    "conversation_messages": {APP: {"SELECT", "INSERT"}},
    # Migration 0020 (phase 4d): orders move through their steps and are never deleted by the API;
    # they go with either account.
    "orders": {APP: {"SELECT", "INSERT", "UPDATE"}},
    # Migration 0021 (phase 4d): a buyer changes or deletes their own rating; reports are only
    # decided, never deleted by the API. Both go with the accounts (and reports with the listing).
    "seller_ratings": {APP: {"SELECT", "INSERT", "UPDATE", "DELETE"}},
    "listing_reports": {APP: {"SELECT", "INSERT", "UPDATE"}},
    # Migration 0023 (PRD H3, notice #219): designs are added and reviewed by the API, and deleted
    # when their designer withdraws one (no file goes with the row); they go with the item or the
    # account.
    "designs": {APP: _FULL},
    # Migration bookkeeping: owner only.
    "alembic_version": {},
}

# Column privileges (migration 0005): what dolab_deleter may read (identifiers, owners, file
# keys), and users.updated_at, which it may lock (SELECT ... FOR UPDATE needs UPDATE on one
# column) but never writes. Step D moves that UPDATE to users.change_seq.
_DELETER_READS = {
    "users": ["id"],
    "items": ["id", "user_id"],
    "item_photos": ["id", "item_id", "user_id", "original_key", "thumb_key"],
    "wear_logs": ["item_id", "user_id"],
    "item_status_changes": ["item_id", "user_id"],
    "donation_items": ["item_id", "donation_id"],
    "donations": ["id", "user_id"],
    "profiles": ["user_id"],
    "refresh_tokens": ["user_id"],
    "password_reset_tokens": ["user_id"],
    "deletion_intents": ["entry_id", "entity_type", "entity_id", "user_id", "created_at"],
    "reconciled_entries": ["entry_id"],
}
COLUMNS: dict[tuple[str, str], dict[str, set[str]]] = {
    (table, column): {DELETER: {"SELECT"}} for table, columns in _DELETER_READS.items() for column in columns
}
# Migration 0013 (step D2a): apply_deletion raises the user's change number and locks the row with
# it; the UPDATE on users.updated_at it had only to lock the row (0005) is gone.
COLUMNS[("users", "change_seq")] = {DELETER: {"SELECT", "UPDATE"}}
COLUMNS[("tombstones", "user_id")] = {DELETER: {"SELECT"}}
# Migration 0014: purge_tombstones reads the records' numbers and ages and raises the floor.
COLUMNS[("tombstones", "seq")] = {DELETER: {"SELECT"}}
COLUMNS[("tombstones", "deleted_at")] = {DELETER: {"SELECT"}}
COLUMNS[("users", "tombstone_floor")] = {DELETER: {"SELECT", "UPDATE"}}
# Migration 0007: the API reads only the key of a queued file, to remove its row.
COLUMNS[("pending_file_deletions", "key")] = {APP: {"SELECT"}}
# apply_deletion locks the item it deletes (migration 0007), as it does the user.
COLUMNS[("items", "updated_at")] = {DELETER: {"UPDATE"}}
# Migration 0008: apply_profile_deletion reads a profile row's version and raises the user's.
COLUMNS[("users", "profile_version")] = {DELETER: {"SELECT", "UPDATE"}}
COLUMNS[("profiles", "version")] = {DELETER: {"SELECT"}}
# Migration 0010 (notice #86, approved by Ali): reconcile_apply reads the version a profile intent is bound to.
COLUMNS[("deletion_intents", "profile_version")] = {DELETER: {"SELECT"}}
# Migration 0010: the API marks a profile intent's ledger entry as confirmed; no other column.
COLUMNS[("deletion_intents", "confirmed_at")] = {APP: {"UPDATE"}}
# Migration 0009 (notice #83): what the restore reader may read, column by column; it writes nothing.
for _table, _columns in {
    "deletion_intents": ["entry_id", "entity_type", "entity_id", "user_id", "created_at", "profile_version"],
    "users": ["id"],
    "items": ["id"],
    "item_photos": ["id"],
    "profiles": ["user_id"],
}.items():
    for _column in _columns:
        COLUMNS.setdefault((_table, _column), {}).setdefault(RESTORER, set()).add("SELECT")
# The queue job may change only these (review of #60, M3): never a row's key or created_at.
for _column in ("attempts", "next_try_at", "last_error", "lease_token"):
    COLUMNS[("pending_file_deletions", _column)] = {FILE_CLEANER: {"UPDATE"}}

# Sequences, functions and standalone types in dolab. Functions: the deleter functions of
# migrations 0005 and 0006, owned by dolab_deleter; nobody else may run them.
SEQUENCES: dict[str, dict[str, set[str]]] = {}
FUNCTIONS: dict[str, dict[str, set[str]]] = {
    "dolab.apply_deletion(text,uuid,uuid)": {APP: {"EXECUTE"}, RESTORER: {"EXECUTE"}},
    # Migration 0008: the server's profile deletion (the reconciliation function from request C).
    "dolab.apply_profile_deletion(uuid,bigint)": {APP: {"EXECUTE"}, RESTORER: {"EXECUTE"}},
    # Migration 0009 (notice #83): profile deletion for the restore, with no version comparison.
    "dolab.apply_restored_profile_deletion(uuid)": {RESTORER: {"EXECUTE"}},
    # Migration 0008: the trigger on profiles (owned by the schema owner); nobody runs it directly.
    "dolab.profiles_require_version()": {},
    "dolab.users_mark_profile_version_raise()": {},
    "dolab.reconcile_apply(uuid,text,uuid,uuid,boolean)": {RECONCILER: {"EXECUTE"}},
    "dolab.reconcile_record_run(timestamp with time zone,timestamp with time zone,integer,integer,integer,"
    "integer,integer,integer,integer,integer,integer)": {RECONCILER: {"EXECUTE"}},
    # Migration 0006 (notice #57).
    "dolab.reconcile_purge_intents(boolean)": {RECONCILER: {"EXECUTE"}},
    "dolab.reconcile_stuck_profile_intents(interval)": {RECONCILER: {"EXECUTE"}},  # migration 0011
    "dolab.purge_tombstones(boolean)": {RECONCILER: {"EXECUTE"}},  # migration 0014 (step D2b)
}
TYPES: dict[str, dict[str, set[str]]] = {}

# Default privileges (pg_default_acl) per creating role: what PUBLIC loses on new objects.
# Each entry: (creator, object type letter) -> privileges left for grantees other than the creator.
DEFAULT_ACL = {
    (OWNER, "f"): {},  # functions: no EXECUTE for PUBLIC
    (OWNER, "T"): {},  # types: no USAGE for PUBLIC
    (DELETER, "f"): {},
    (DELETER, "T"): {},
}
