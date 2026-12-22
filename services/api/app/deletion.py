"""Deletions with a ledger entry first (plan 4.10.1 and 4.10.1د, as decided by Ali 2026-11-25).

Order, for deleting an item, a photo or an account:
1. Record the intent (deletion_intents), committed on its own.
2. Write the signed ledger entry and wait for the confirmation (three tries, two seconds).
3. If that fails: remove the intent (one try) and answer 503. Nothing is deleted, even if
   removing the intent fails too (an intent without an entry is never acted on).
4. If it worked: delete, and remove the intent, in one transaction, and commit.
5. The caller then deletes the photo files.

So every committed deletion, in any copy of the database, has an entry in the ledger written
before it. If step 4 fails after the entry was written, the entry and the intent both remain:
the reconciliation job (next part of step C) completes that deletion.

One entry per request: deleting an account is one "user" entry, however many photos it had.

Step 4 runs the one deletion logic (plan 4.10.1د; Ali's decision 2026-11-26): on PostgreSQL the
function dolab.apply_deletion, which the reconciliation function reconcile_apply also uses; on
SQLite (development and tests only, no PL/pgSQL) the same statements in Python below. A test on
PostgreSQL runs both on the same data and compares every affected table and the file keys
(tests/test_pg_deleter_functions.py), so they cannot drift apart.

Step 4 also queues the photo files in pending_file_deletions, in the same transaction (plan
4.10.3, notice #59). Step 5 then deletes them from storage, only after the commit, and removes
their rows; a file it could not delete keeps its row for the queue job (app.jobs.file_deletions).

Profile deletion (DELETE /me/profile, notice #86, request C) has its own flow with a "profile"
entry (format v2): delete_profile_with_ledger below. A PUT is refused with 409
profile_deletion_pending while such an intent is confirmed, or unconfirmed and under a minute old.
Known residual case (design, section 3): if the server dies after the ledger confirmed the entry
but before the intent was confirmed, a PUT is accepted after that minute; the reconciliation job
then finds the profile written after the intent's version and records 'superseded'.

"""
import logging
import time
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy import delete, or_, select, text, update
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from . import clock, ledger, ledger_store, market, profile_version, sync
from .config import settings
from .db import SessionLocal, is_sqlite
from .models import (
    DeletionIntent, Donation, DonationItem, Item, ItemPhoto, ItemStatusChange, Listing, PasswordResetToken,
    PendingFileDeletion, Profile, RefreshToken, Tombstone, User, WearLog,
)

log = logging.getLogger("dolab.deletion")

signing_key = ledger.private_key_from_seed(settings.ledger_signing_key)


def _record_intent(entry: ledger.Entry) -> None:
    with SessionLocal.begin() as db:
        db.add(DeletionIntent(entry_id=entry.entry_id, entity_type=entry.entity_type, entity_id=entry.entity_id,
                              user_id=entry.user_id, created_at=clock.now()))


def _remove_intent(entry_id: str) -> None:
    with SessionLocal.begin() as db:
        db.execute(delete(DeletionIntent).where(DeletionIntent.entry_id == entry_id))


class NotFound(LookupError):
    """The entity does not exist for this user (the function raises no_data_found)."""


def _keys(photos) -> list[str]:
    return [key for p in photos for key in (p.original_key, p.thumb_key)]


def _delete_profile_row(db: Session, user_id: str) -> None:
    """The profile row, with the account. On PostgreSQL only the deleter may delete it (the
    trigger of migration 0008); the parity test runs this twin there and replaces this step."""
    db.execute(delete(Profile).where(Profile.user_id == user_id))


def python_deletion(db: Session, entity_type: str, entity_id: str, user_id: str) -> list[str]:
    """The deletion statements of dolab.apply_deletion, for SQLite. Not committed. Returns the
    photo file keys to delete, each once, and queues them in pending_file_deletions in the same
    transaction (one INSERT; a key already queued is left as it is). Keep in step with
    migration 0007 (the parity test checks it)."""
    keys = list(dict.fromkeys(_delete_rows(db, entity_type, entity_id, user_id)))
    if keys:
        _queue_files(db, keys)
    return keys


# A newly queued file is first due for the queue job this long after the deletion, so the job
# rarely takes it while the server's immediate attempt is still working on it (migration 0007).
# Rarely, not never: an immediate attempt slowed by storage timeouts can still be running when
# the row comes due. The overlap is then a second delete of the same key, harmless because a
# queued key is never reused; and the server's removal of the row waits at most its lock timeout.
FIRST_TRY_DELAY = timedelta(minutes=5)


def _queue_files(db: Session, keys: list[str]) -> None:
    """SQLite's INSERT ... ON CONFLICT DO NOTHING, one statement for all keys."""
    now = clock.now()
    due = now + FIRST_TRY_DELAY
    db.execute(sqlite_insert(PendingFileDeletion)
               .values([{"key": k, "attempts": 0, "next_try_at": due, "created_at": now} for k in keys])
               .on_conflict_do_nothing())


def _record_tombstone(db: Session, entity_type: str, entity_id: str, user_id: str) -> None:
    """The sync's deletion record, with the user's next change number (migration 0013). On
    PostgreSQL only the deleter writes these; the parity test records this call instead."""
    db.add(Tombstone(entity_type=entity_type, entity_id=entity_id, user_id=user_id,
                     seq=sync.next_seq(db, user_id), deleted_at=clock.now()))
    db.flush()


def _delete_tombstones(db: Session, user_id: str) -> None:
    db.execute(delete(Tombstone).where(Tombstone.user_id == user_id))


def _delete_rows(db: Session, entity_type: str, entity_id: str, user_id: str) -> list[str]:
    if entity_type == "item":
        if db.scalar(select(Item.id).where(Item.id == entity_id, Item.user_id == user_id)) is None:
            raise NotFound("no such item for this user")
        keys = _keys(db.execute(select(ItemPhoto.original_key, ItemPhoto.thumb_key)
                                .where(ItemPhoto.item_id == entity_id)).all())
        db.execute(delete(WearLog).where(WearLog.item_id == entity_id))
        db.execute(delete(ItemStatusChange).where(ItemStatusChange.item_id == entity_id))
        db.execute(delete(DonationItem).where(DonationItem.item_id == entity_id))
        # Explicit statements in dependency order: the models declare no relationships, so the ORM
        # would not know the photos must go before the item (PostgreSQL enforces the foreign key).
        db.execute(delete(ItemPhoto).where(ItemPhoto.item_id == entity_id))
        db.execute(delete(Item).where(Item.id == entity_id))
        _record_tombstone(db, "item", entity_id, user_id)
        return keys
    if entity_type == "photo":
        rows = db.execute(select(ItemPhoto.original_key, ItemPhoto.thumb_key)
                          .where(ItemPhoto.id == entity_id, ItemPhoto.user_id == user_id)).all()
        if not rows:
            raise NotFound("no such photo for this user")
        db.execute(delete(ItemPhoto).where(ItemPhoto.id == entity_id))
        _record_tombstone(db, "photo", entity_id, user_id)
        return _keys(rows)
    if entity_type == "user":
        if entity_id != user_id or db.scalar(select(User.id).where(User.id == user_id)) is None:
            raise NotFound("no such account")
        keys = _keys(db.execute(select(ItemPhoto.original_key, ItemPhoto.thumb_key)
                                .where(ItemPhoto.user_id == user_id)).all())
        db.execute(delete(ItemPhoto).where(ItemPhoto.user_id == user_id))
        donation_ids = select(Donation.id).where(Donation.user_id == user_id)
        db.execute(delete(DonationItem).where(DonationItem.donation_id.in_(donation_ids)))
        db.execute(delete(Donation).where(Donation.user_id == user_id))
        db.execute(delete(WearLog).where(WearLog.user_id == user_id))
        db.execute(delete(ItemStatusChange).where(ItemStatusChange.user_id == user_id))
        db.execute(delete(Item).where(Item.user_id == user_id))
        _delete_profile_row(db, user_id)
        db.execute(delete(RefreshToken).where(RefreshToken.user_id == user_id))
        db.execute(delete(PasswordResetToken).where(PasswordResetToken.user_id == user_id))
        _delete_tombstones(db, user_id)
        db.execute(delete(User).where(User.id == user_id))
        return keys
    raise ValueError("unknown entity type")


def function_deletion(db: Session, entity_type: str, entity_id: str, user_id: str) -> list[str]:
    """dolab.apply_deletion on PostgreSQL. Not committed. Returns the photo file keys."""
    db.flush()
    return list(db.scalars(text("SELECT dolab.apply_deletion(:entity_type, CAST(:entity_id AS uuid), "
                                "CAST(:user_id AS uuid))"),
                           {"entity_type": entity_type, "entity_id": entity_id, "user_id": user_id}))


def _cancel_orders(db: Session, item_id: str, user_id: str) -> None:
    """Before an item goes: its listings go with it, so their open orders are cancelled by the
    seller, in the same transaction (phase 4h). Otherwise an order would stay accepted with no
    listing left to complete it on. The locks follow the market's order (account, listing, then
    orders); a buyer ordering at this moment holds the listing first, or finds it gone.

    Not part of dolab.apply_deletion: a deletion that the reconciliation job completes after a
    crash leaves the order open, and either side can still cancel it."""
    listings = select(Listing).where(Listing.item_id == item_id, Listing.seller_id == user_id)
    if db.scalar(listings.with_only_columns(Listing.id).limit(1)) is None:
        return
    sync.lock_user(db, user_id)
    for listing in db.scalars(listings.order_by(Listing.id).with_for_update()):
        market.end_orders(db, listing, "cancelled", cancelled_by="seller")
    db.flush()


def apply_deletion(db: Session, entity_type: str, entity_id: str, user_id: str) -> list[str]:
    """The one deletion logic: the PostgreSQL function, or its Python twin on SQLite; for an item,
    after cancelling the open orders on it."""
    if entity_type == "item":
        _cancel_orders(db, entity_id, user_id)
    if is_sqlite:
        return python_deletion(db, entity_type, entity_id, user_id)
    return function_deletion(db, entity_type, entity_id, user_id)


def delete_with_ledger(db: Session, entity_type: str, entity_id: str, user_id: str) -> list[str]:
    """Delete one item, photo or account (steps 1 to 4 above) and return the photo file keys
    for the caller to delete (step 5). Raises 503 if the ledger entry cannot be written."""
    entry = ledger.make_entry(signing_key, settings.ledger_key_id, entity_type, entity_id, user_id, clock.now(),
                              environment=settings.environment)
    _record_intent(entry)
    try:
        ledger_store.write_entry(ledger_store.writer, entry)
    except ledger_store.LedgerUnavailable as error:
        try:
            _remove_intent(entry.entry_id)
        except Exception:  # left for the clean-up of old intents; nothing was deleted
            log.exception("deletion intent left behind after a failed ledger write: %s", entry.entry_id)
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "deleting is unavailable for a moment, try again shortly",
                            headers={"Retry-After": "30"}) from error
    for attempt in range(DELETION_TRIES):
        try:
            keys = apply_deletion(db, entity_type, entity_id, user_id)
            db.execute(delete(DeletionIntent).where(DeletionIntent.entry_id == entry.entry_id))
            db.commit()
            return keys
        except Exception as error:
            db.rollback()
            code = _sqlstate(error)
            if isinstance(error, NotFound) or code == _NO_DATA_FOUND:
                # The entity went in the meantime: another deletion (an account deletion that
                # this one waited for) removed it first. Nothing was deleted here; this request
                # did not happen, so its intent goes and the answer is 404, not an error.
                _remove_intent_quietly(entry.entry_id)
                raise HTTPException(status.HTTP_404_NOT_FOUND, f"{entity_type} not found") from error
            if code in _RETRYABLE and attempt + 1 < DELETION_TRIES:
                # PostgreSQL ended this transaction to break a deadlock: nothing of it was kept
                # (the session was rolled back above, so the next try starts a new transaction),
                # the intent and the ledger entry stand, so running the deletion again is safe.
                # Not hidden: logged, and raised if it recurs.
                log.warning("deletion retried after PostgreSQL error %s (try %d of %d)", code, attempt + 1,
                            DELETION_TRIES)
                continue
            raise
    raise AssertionError("unreachable")


def delete_profile_with_ledger(db: Session, user_id: str) -> None:
    """DELETE /me/profile through the ledger (notice #86, request C; design
    docs/proposals/profile-deletion-ledger-v2.md, section 2).

    1. In one transaction: raise the user's profile version (this takes the user's row, so a write
       based on an earlier version is refused from now on), and record a profile intent bound to
       that version V. 404 if the account is gone.
    2. Write the signed v2 entry and wait for the confirmation. If that fails: remove the intent
       (one try) and answer 503. The profile stays; the raised version stays raised.
    3. Confirm the intent (a PUT is refused with 409 profile_deletion_pending from now on). A
       database error is retried; if it persists, 503 and nothing is deleted (_confirm_intent).
    4. In one transaction: delete the profile if it was written at or before V (dolab.
       apply_profile_deletion), remove this user's profile intents bound to V or lower, commit. A profile written after V is left
       alone ('superseded'). If this fails after step 2, the entry and the intent remain and the
       reconciliation job completes the deletion.
    """
    created = clock.now()
    with SessionLocal.begin() as intent_db:
        bound_to = profile_version.raise_version(intent_db, user_id)
        if bound_to is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "account not found")
        entry = ledger.make_entry(signing_key, settings.ledger_key_id, "profile", user_id, user_id, created,
                                  environment=settings.environment)
        intent_db.add(DeletionIntent(entry_id=entry.entry_id, entity_type="profile", entity_id=user_id,
                                     user_id=user_id, created_at=created, profile_version=bound_to))
    try:
        ledger_store.write_entry(ledger_store.writer, entry)
    except ledger_store.LedgerUnavailable as error:
        try:
            _remove_intent(entry.entry_id)
        except Exception:  # left for the clean-up of old intents; nothing was deleted
            log.exception("deletion intent left behind after a failed ledger write: %s", entry.entry_id)
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "deleting is unavailable for a moment, try again shortly",
                            headers={"Retry-After": "30"}) from error
    if not _confirm_intent(entry.entry_id):
        log.info("profile deletion %s was settled before its confirmation; nothing left to do", entry.entry_id)
        return
    for attempt in range(DELETION_TRIES):
        try:
            if profile_version.current(db, user_id) is None:
                db.rollback()
                _remove_intent_quietly(entry.entry_id)
                raise HTTPException(status.HTTP_404_NOT_FOUND, "account not found")
            outcome = profile_version.delete_profile(db, user_id, bound_to)
            # This deletion covers every earlier profile deletion of this user: the profile is now
            # gone if it was written at or before V, so any intent bound to V or lower has nothing
            # left to do (second review of #90, approved by Ali). Without this, an earlier intent
            # left confirmed by a failed step 4 would keep refusing the user's writes until the
            # reconciliation job runs. Only this user's profile intents; a later one (bound above
            # V) stays for its own request. Same transaction, the user's row is locked.
            db.execute(delete(DeletionIntent).where(DeletionIntent.user_id == user_id,
                                                    DeletionIntent.entity_type == "profile",
                                                    DeletionIntent.profile_version <= bound_to))
            db.commit()
            # 'superseded' (a profile written after this deletion was asked for, kept) is logged so
            # it can be traced; the reconciliation job records its own in the audit log.
            log.log(logging.WARNING if outcome == "superseded" else logging.INFO,
                    "profile deletion %s bound to version %d: %s", entry.entry_id, bound_to, outcome)
            return
        except HTTPException:
            raise
        except Exception as error:
            db.rollback()
            code = _sqlstate(error)
            if code in _RETRYABLE and attempt + 1 < DELETION_TRIES:
                log.warning("profile deletion retried after PostgreSQL error %s (try %d of %d)", code, attempt + 1,
                            DELETION_TRIES)
                continue
            raise


# Step 3 is retried a few times, then given up with a 503 and the intent kept (second review of
# #90, Ali's decision): the deletion is not carried on without a confirmed intent.
CONFIRM_TRIES = 3
CONFIRM_BACKOFF_SECONDS = 0.05


def _confirm_intent_once(entry_id: str) -> bool:
    """True if the intent was there and is now confirmed; False if it was gone."""
    with SessionLocal.begin() as db:
        result = db.execute(update(DeletionIntent).where(DeletionIntent.entry_id == entry_id)
                            .values(confirmed_at=clock.now()))
        return result.rowcount == 1


def _confirm_intent(entry_id: str) -> bool:
    """Mark the intent's entry as confirmed (design, section 2, step 3): one UPDATE of
    confirmed_at, the only column of deletion_intents the app role may change (migration 0010).
    Returns False if the row is gone: the reconciliation job already completed the deletion from
    the ledger entry, or a later deletion covered it. Nothing is put back, and the caller skips
    step 4 (Ali's decision on #86: one row updated, or the intent was settled elsewhere).

    A database error is retried CONFIRM_TRIES times in all. If it persists: 503, and nothing is
    deleted. The intent stays as it is (unconfirmed, so it refuses writes for UNCONFIRMED_BLOCKS
    only) and the entry stays in the ledger: the reconciliation job completes the deletion, or
    deletes nothing if a newer profile was written ('superseded'); a new DELETE covers it."""
    for attempt in range(CONFIRM_TRIES):
        try:
            return _confirm_intent_once(entry_id)
        except SQLAlchemyError as error:
            if attempt + 1 < CONFIRM_TRIES:
                log.warning("confirming deletion intent %s retried after %s (try %d of %d)", entry_id,
                            type(error).__name__, attempt + 1, CONFIRM_TRIES)
                time.sleep(CONFIRM_BACKOFF_SECONDS * 2 ** attempt)
                continue
            log.error("deletion intent %s left unconfirmed after %d tries (%s); its ledger entry stands",
                      entry_id, CONFIRM_TRIES, type(error).__name__)
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE,
                                "deleting is unavailable for a moment, try again shortly",
                                headers={"Retry-After": "30"}) from error


# An intent whose ledger write is still unconfirmed blocks a profile write for this long: enough
# for the write to be confirmed, short enough that an orphan (a crash between step 1 and its
# removal) does not block the user for good (design, section 3).
UNCONFIRMED_BLOCKS = timedelta(minutes=1)


def profile_deletion_pending(db: Session, user_id: str) -> bool:
    """True if this user has a profile deletion under way: an intent whose entry is confirmed, or
    one younger than UNCONFIRMED_BLOCKS. Call with the user's row already locked."""
    return db.scalar(
        select(DeletionIntent.entry_id)
        .where(DeletionIntent.user_id == user_id, DeletionIntent.entity_type == "profile",
               or_(DeletionIntent.confirmed_at.is_not(None),
                   DeletionIntent.created_at > clock.now() - UNCONFIRMED_BLOCKS))
        .limit(1)
    ) is not None


# A deletion that PostgreSQL rolls back to break a lock cycle is tried once more (review of #60,
# High 2). With the lock order users before items (apply_deletion, reconcile_apply and the item
# routes' _own_item), no cycle is known between deletions and the API's own writes; this covers
# one that is not. Any other error, or a second one, is raised as it is.
DELETION_TRIES = 2
# deadlock_detected only. serialization_failure (40001) cannot happen here: the deletion runs in
# READ COMMITTED, where PostgreSQL does not raise it; it is not retried.
_RETRYABLE = {"40P01"}
_NO_DATA_FOUND = "P0002"  # raised by dolab.apply_deletion when the entity is not there


def _remove_intent_quietly(entry_id: str) -> None:
    try:
        _remove_intent(entry_id)
    except Exception:  # noqa: BLE001 - an old intent is removed by the reconciliation clean-up
        log.warning("deletion intent left behind after a 404: %s", entry_id)


def _sqlstate(error: BaseException) -> str | None:
    original = getattr(error, "orig", error)
    return getattr(original, "sqlstate", None) or getattr(original, "pgcode", None)
