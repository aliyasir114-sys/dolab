"""GET /v1/sync and the user's change numbers (plan 4.8.2 and 4.8.3, S1-S10; step D2a, notice #100)."""
import base64
import dataclasses
import threading

import pytest
from sqlalchemy import update

from app import sync
from app.config import settings
from app.db import SessionLocal, engine
from app.models import User
from tests.items import patch_item
from tests.profiles import save_profile
from tests.test_photos import make_image

SHIRT = {"name": "Classic white shirt", "category": "shirt"}


def pull(client, headers, cursor=None, limit=None):
    query = {}
    if cursor is not None:
        query["cursor"] = cursor
    if limit is not None:
        query["limit"] = limit
    return client.get("/sync", params=query, headers=headers)


def pull_all(client, headers, cursor=None, limit=500, keep_settings=False):
    """Every page from `cursor`; returns (changes, last cursor, number of pages). The settings
    (always in a full sync, step D2b) are left out unless asked for: tests/test_settings_sync.py."""
    changes, pages = [], 0
    while True:
        page = pull(client, headers, cursor, limit)
        assert page.status_code == 200, page.text
        body = page.json()
        changes += body["changes"]
        cursor = body["next_cursor"]
        pages += 1
        if not body["has_more"]:
            if not keep_settings:
                changes = [c for c in changes if c["type"] != "settings"]
            return changes, cursor, pages


def new_item(client, headers, name="Shirt") -> str:
    return client.post("/items", json={**SHIRT, "name": name}, headers=headers).json()["id"]


def user_id(client, headers) -> str:
    return client.get("/me", headers=headers).json()["id"]


def test_a_new_account_has_only_its_settings_to_sync(client, signup):
    headers = signup()
    first = pull(client, headers)
    assert first.status_code == 200
    assert first.headers["Cache-Control"] == "no-store"
    assert [(c["type"], c["seq"]) for c in first.json()["changes"]] == [("settings", 0)]
    assert first.json()["has_more"] is False
    again = pull(client, headers, first.json()["next_cursor"])
    assert again.json() == {"changes": [], "next_cursor": first.json()["next_cursor"], "has_more": False}


def test_items_photos_and_wears_arrive_in_change_order(client, signup):
    headers = signup()
    item_id = new_item(client, headers)
    photo = client.post(f"/items/{item_id}/photos", files={"file": ("p.jpg", make_image(), "image/jpeg")},
                        headers=headers).json()
    client.post(f"/items/{item_id}/wear", headers=headers)
    changes, _, _ = pull_all(client, headers)
    # The wear changed the item again (its count), so the item comes last, as it is now.
    assert [c["type"] for c in changes] == ["photo", "wear", "item"]
    assert [c["seq"] for c in changes] == sorted(c["seq"] for c in changes)
    assert changes[0]["photo"]["id"] == photo["id"]
    assert "url" not in str(changes[0]["photo"])  # no expiring links in the sync
    assert changes[1]["wear"]["item_id"] == item_id
    assert changes[2]["item"]["wear_count"] == 1
    assert changes[2]["item"]["cover_thumb_url"] is None


def test_s1_pages_hold_every_item_once(client, signup):
    headers = signup()
    made = {new_item(client, headers, f"item {i}") for i in range(120)}
    changes, _, pages = pull_all(client, headers, limit=50)
    assert pages == 3
    ids = [c["item"]["id"] for c in changes]
    assert len(ids) == len(set(ids)) == 120
    assert set(ids) == made


def test_s2_an_item_changed_between_pages_comes_again_as_it_is_now(client, signup):
    headers = signup()
    ids = [new_item(client, headers, f"item {i}") for i in range(4)]
    first = pull(client, headers, sync.make_cursor(0), limit=2).json()  # a cursor: no settings at 0
    assert [c["item"]["id"] for c in first["changes"]] == ids[:2]
    patch_item(client, ids[0], {"name": "renamed"}, headers)
    rest, _, _ = pull_all(client, headers, first["next_cursor"], limit=2)
    assert [c["item"]["id"] for c in rest] == [ids[2], ids[3], ids[0]]
    assert rest[-1]["item"]["name"] == "renamed"


def test_s4_a_deleted_item_is_a_record_with_its_id_only(client, signup):
    headers = signup()
    item_id = new_item(client, headers)
    client.post(f"/items/{item_id}/photos", files={"file": ("p.jpg", make_image(), "image/jpeg")}, headers=headers)
    _, cursor, _ = pull_all(client, headers)
    assert client.delete(f"/items/{item_id}", headers=headers).status_code == 204
    changes, _, _ = pull_all(client, headers, cursor)
    assert changes == [{"seq": changes[0]["seq"], "type": "deleted", "item": None, "photo": None, "wear": None,
                        "deleted": {"entity_type": "item", "entity_id": item_id}, "settings": None}]


def test_a_deleted_photo_is_a_record_of_its_own(client, signup):
    headers = signup()
    item_id = new_item(client, headers)
    photo = client.post(f"/items/{item_id}/photos", files={"file": ("p.jpg", make_image(), "image/jpeg")},
                        headers=headers).json()
    _, cursor, _ = pull_all(client, headers)
    assert client.delete(f"/items/{item_id}/photos/{photo['id']}", headers=headers).status_code == 204
    changes, _, _ = pull_all(client, headers, cursor)
    assert [(c["type"], c["deleted"]) for c in changes] == [("deleted", {"entity_type": "photo", "entity_id": photo["id"]})]


def test_a_full_sync_after_deletions_shows_only_what_is_left(client, signup):
    headers = signup()
    keep, drop = new_item(client, headers, "keep"), new_item(client, headers, "drop")
    client.delete(f"/items/{drop}", headers=headers)
    changes, _, _ = pull_all(client, headers)
    assert [(c["type"], (c["item"] or {}).get("id")) for c in changes] == [("item", keep), ("deleted", None)]


def test_s6_the_same_cursor_gives_the_same_page(client, signup):
    headers = signup()
    for i in range(3):
        new_item(client, headers, f"item {i}")
    first = pull(client, headers, limit=2).json()
    assert [c["type"] for c in first["changes"]] == ["settings", "item"]
    assert pull(client, headers, limit=2).json() == first
    second = pull(client, headers, first["next_cursor"], limit=2).json()
    assert pull(client, headers, first["next_cursor"], limit=2).json() == second


@pytest.mark.parametrize("bad", ["x", "djE6MC4x!", base64.urlsafe_b64encode(b"v2:0.1").decode(),
                                 base64.urlsafe_b64encode(b"v1:0.01").decode(), "A" * 65])
def test_s9_a_malformed_cursor_is_400(client, signup, bad):
    headers = signup()
    refused = pull(client, headers, bad)
    assert refused.status_code == 400
    assert refused.json()["detail"] == {"code": "bad_cursor"}


def test_s5_a_cursor_older_than_the_kept_deletion_records_needs_a_full_sync(client, signup):
    headers = signup()
    new_item(client, headers)
    _, cursor, _ = pull_all(client, headers)  # at 1
    new_item(client, headers)
    with SessionLocal() as db:  # as the purge of old records will (not written yet: request D2b)
        db.execute(update(User).where(User.id == user_id(client, headers)).values(tombstone_floor=2))
        db.commit()
    gone = pull(client, headers, cursor)
    assert gone.status_code == 410
    assert gone.json()["detail"] == {"code": "full_sync_required"}
    assert pull(client, headers).status_code == 200  # without a cursor: from scratch


def test_a_cursor_ahead_of_the_account_needs_a_full_sync(client, signup):
    headers = signup()
    new_item(client, headers)
    assert pull(client, headers, sync.make_cursor(99)).status_code == 410


def test_a_cursor_from_another_restore_generation_needs_a_full_sync(client, signup, monkeypatch):
    headers = signup()
    new_item(client, headers)
    _, cursor, _ = pull_all(client, headers)
    # The same database after a restore: the deploy raises the generation (decision D-Q1).
    monkeypatch.setattr(sync, "settings", dataclasses.replace(settings, restore_generation=1))
    assert pull(client, headers, cursor).status_code == 410
    _, fresh, _ = pull_all(client, headers)
    assert sync.read_cursor(fresh) == (1, 1)


def test_s10_each_account_syncs_its_own_rows_with_its_own_numbers(client, signup):
    mine = signup("mine@example.com")
    theirs = signup("theirs@example.com")
    my_item = new_item(client, mine, "mine")
    new_item(client, theirs, "theirs")
    new_item(client, theirs, "theirs too")
    my_changes, _, _ = pull_all(client, mine)
    their_changes, _, _ = pull_all(client, theirs)
    assert [c["item"]["id"] for c in my_changes] == [my_item]
    assert [c["seq"] for c in my_changes] == [1]
    assert [c["seq"] for c in their_changes] == [1, 2]


def test_p4_the_profile_is_never_in_the_sync(client, signup):
    headers = signup()
    save_profile(client, headers, {"height_cm": 173.25, "usual_size": "XL"})
    new_item(client, headers)
    text = pull(client, headers).text
    assert "height_cm" not in text and "173.25" not in text and "XL" not in text


def test_a_patch_and_a_donation_take_new_numbers_and_a_wear_takes_two(client, signup):
    headers = signup()
    item_id = new_item(client, headers)  # 1
    patch_item(client, item_id, {"name": "renamed"}, headers)  # 2
    patch_item(client, item_id, {"name": "renamed"}, headers)  # nothing changed: no number
    client.post(f"/items/{item_id}/wear", headers=headers)  # 3 (wear), 4 (item)
    client.post("/donations", json={"item_ids": [item_id], "recipient_type": "charity"}, headers=headers)  # 5
    with SessionLocal() as db:
        assert db.get(User, user_id(client, headers)).change_seq == 5


@pytest.mark.skipif(engine.dialect.name != "postgresql", reason="needs PostgreSQL")
def test_s3_parallel_writes_take_distinct_numbers_without_gaps(client, signup):
    headers = signup()
    ids = [new_item(client, headers, f"item {i}") for i in range(10)]
    barrier = threading.Barrier(20)
    pulled: list = []
    state = {"cursor": None}
    stop = threading.Event()

    def write(i: int) -> None:
        barrier.wait()
        for n in range(5):
            patch_item(client, ids[i % 10], {"name": f"w{i}-{n}"}, headers)

    def reader() -> None:
        while not stop.is_set():
            changes, state["cursor"], _ = pull_all(client, headers, state["cursor"])
            pulled.extend(changes)

    threads = [threading.Thread(target=write, args=(i,)) for i in range(20)]
    watcher = threading.Thread(target=reader)
    watcher.start()
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=120)
    stop.set()
    watcher.join(timeout=60)
    caught_up, _, _ = pull_all(client, headers, state["cursor"])  # what came after its last page
    pulled.extend(caught_up)
    final, _, _ = pull_all(client, headers)
    with SessionLocal() as db:
        top = db.get(User, user_id(client, headers)).change_seq
    # 10 creations and 100 changes, numbered 1 to 110; each item's last number is what a full sync shows.
    assert top == 110
    assert sorted(c["seq"] for c in final) == sorted({c["seq"] for c in final})
    # A reader that kept its cursor ends with every item in its latest state.
    latest = {c["item"]["id"]: c["item"]["version"] for c in pulled if c["type"] == "item"}
    assert latest == {c["item"]["id"]: c["item"]["version"] for c in final}
