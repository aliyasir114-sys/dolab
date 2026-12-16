"""Writes sent again with an Idempotency-Key, and client-made item ids (plan 4.8.3, S7 and S8;
step D3, notice #100)."""
import threading
import uuid
from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app import idempotency
from app.db import SessionLocal, engine
from app.models import IdempotencyKey, Item, ItemPhoto
from tests.test_photos import make_image

SHIRT = {"name": "Classic white shirt", "category": "shirt"}


def keyed(headers, key=None):
    return {**headers, "Idempotency-Key": key or str(uuid.uuid4())}


def count(model, **where) -> int:
    with SessionLocal() as db:
        query = select(func.count()).select_from(model)
        for column, value in where.items():
            query = query.where(getattr(model, column) == value)
        return db.scalar(query)


def test_s7_a_creation_sent_again_with_its_key_is_done_once(client, signup):
    headers = keyed(signup())
    first = client.post("/items", json=SHIRT, headers=headers)
    again = client.post("/items", json=SHIRT, headers=headers)
    assert first.status_code == again.status_code == 201
    assert again.json() == first.json()
    assert again.headers["Idempotent-Replayed"] == "true"
    assert "Idempotent-Replayed" not in first.headers
    assert count(Item) == 1


def test_without_a_key_each_request_is_its_own(client, signup):
    headers = signup()
    client.post("/items", json=SHIRT, headers=headers)
    client.post("/items", json=SHIRT, headers=headers)
    assert count(Item) == 2


def test_s8_the_same_key_for_another_request_is_422(client, signup):
    headers = keyed(signup())
    client.post("/items", json=SHIRT, headers=headers)
    refused = client.post("/items", json={**SHIRT, "name": "Another"}, headers=headers)
    assert refused.status_code == 422
    assert refused.json()["detail"] == {"code": "idempotency_key_reused"}
    assert count(Item) == 1


@pytest.mark.parametrize("bad", ["x", "ABCDEF00-0000-4000-8000-000000000000", "0" * 36])
def test_a_malformed_key_is_400(client, signup, bad):
    refused = client.post("/items", json=SHIRT, headers={**signup(), "Idempotency-Key": bad})
    assert refused.status_code == 400
    assert refused.json()["detail"] == {"code": "bad_idempotency_key"}
    assert count(Item) == 0


def test_a_failed_write_keeps_no_key(client, signup):
    headers = keyed(signup())
    assert client.post("/items", json={**SHIRT, "status": "donated"}, headers=headers).status_code == 422
    assert client.post("/items", json=SHIRT, headers=headers).status_code == 201  # the key was free


def test_each_account_has_its_own_keys(client, signup):
    key = str(uuid.uuid4())
    client.post("/items", json=SHIRT, headers=keyed(signup("a@example.com"), key))
    other = client.post("/items", json=SHIRT, headers=keyed(signup("b@example.com"), key))
    assert other.status_code == 201
    assert "Idempotent-Replayed" not in other.headers
    assert count(Item) == 2


def test_an_expired_key_is_a_new_request(client, signup, monkeypatch):
    monkeypatch.setattr(idempotency, "KEEP", timedelta(seconds=-1))  # every saved key is already old
    headers = keyed(signup())
    client.post("/items", json=SHIRT, headers=headers)
    assert client.post("/items", json=SHIRT, headers=headers).status_code == 201
    assert count(Item) == 2
    assert count(IdempotencyKey) == 1  # the expired one was dropped


def test_a_change_sent_again_gets_its_first_answer(client, signup):
    headers = signup()
    item = client.post("/items", json=SHIRT, headers=headers).json()
    retry = keyed(headers)
    body = {"name": "Linen", "base_version": item["version"]}
    first = client.patch(f"/items/{item['id']}", json=body, headers=retry)
    again = client.patch(f"/items/{item['id']}", json=body, headers=retry)
    assert again.json() == first.json()
    assert again.json()["version"] == "0.2"
    assert client.get(f"/items/{item['id']}", headers=headers).json()["version"] == "0.2"


def test_a_photo_sent_again_is_stored_once(client, signup):
    headers = signup()
    item_id = client.post("/items", json=SHIRT, headers=headers).json()["id"]
    retry = keyed(headers)
    image = make_image()
    first = client.post(f"/items/{item_id}/photos", files={"file": ("p.jpg", image, "image/jpeg")}, headers=retry)
    again = client.post(f"/items/{item_id}/photos", files={"file": ("p.jpg", image, "image/jpeg")}, headers=retry)
    assert first.status_code == again.status_code == 201
    assert again.json()["id"] == first.json()["id"]
    assert count(ItemPhoto) == 1
    other = client.post(f"/items/{item_id}/photos", files={"file": ("q.jpg", make_image(size=(30, 30)), "image/jpeg")},
                        headers=retry)
    assert other.status_code == 422  # another file under the same key


def test_a_settings_change_sent_again_gets_its_first_answer(client, signup):
    headers = signup()
    retry = keyed(headers)
    body = {"timezone": "Africa/Juba", "base_version": "0.1"}
    first = client.patch("/me/settings", json=body, headers=retry)
    again = client.patch("/me/settings", json=body, headers=retry)
    assert again.json() == first.json() == {
        "locale": "ar", "timezone": "Africa/Juba", "unworn_days": 60, "country": None, "version": "0.2", "conflicts": []}


def test_deleting_the_account_removes_its_keys(client, signup):
    headers = keyed(signup())
    client.post("/items", json=SHIRT, headers=headers)
    assert client.delete("/me", headers=headers).status_code == 204
    assert count(IdempotencyKey) == 0


# ---------------------------------------------------------------- client-made ids

def test_the_client_may_name_the_item(client, signup):
    headers = signup()
    item_id = str(uuid.uuid4())
    created = client.post("/items", json={**SHIRT, "id": item_id}, headers=headers)
    assert created.status_code == 201
    assert created.json()["id"] == item_id
    assert client.get(f"/items/{item_id}", headers=headers).status_code == 200


def test_an_id_already_used_by_anyone_is_409(client, signup):
    item_id = str(uuid.uuid4())
    client.post("/items", json={**SHIRT, "id": item_id}, headers=signup("a@example.com"))
    refused = client.post("/items", json={**SHIRT, "id": item_id}, headers=signup("b@example.com"))
    assert refused.status_code == 409
    assert refused.json()["detail"] == {"code": "id_taken"}


def test_the_id_of_a_deleted_item_is_never_used_again(client, signup):
    headers = signup()
    item_id = str(uuid.uuid4())
    client.post("/items", json={**SHIRT, "id": item_id}, headers=headers)
    client.delete(f"/items/{item_id}", headers=headers)
    assert client.post("/items", json={**SHIRT, "id": item_id}, headers=headers).status_code == 409


@pytest.mark.parametrize("bad", ["x", "ABCDEF00-0000-4000-8000-000000000000"])
def test_a_malformed_id_is_422(client, signup, bad):
    assert client.post("/items", json={**SHIRT, "id": bad}, headers=signup()).status_code == 422


@pytest.mark.skipif(engine.dialect.name != "postgresql", reason="needs PostgreSQL")
def test_copies_sent_at_once_are_done_once(client, signup):
    headers = keyed(signup())
    barrier = threading.Barrier(6)
    results: list = [None] * 6

    def run(i: int) -> None:
        barrier.wait()
        results[i] = client.post("/items", json=SHIRT, headers=headers)

    threads = [threading.Thread(target=run, args=(i,)) for i in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=60)
    assert [r.status_code for r in results] == [201] * 6
    assert len({r.json()["id"] for r in results}) == 1
    assert count(Item) == 1
