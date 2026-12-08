"""Item versions and field-level conflicts (plan 4.8.1 and 4.8.3, C1-C8; step D1, notice #100).

Two devices are two PATCHes based on the same version the client read before either was sent.
"""
import dataclasses
import threading

import pytest
from sqlalchemy import func, select

from app import item_version
from app.config import settings
from app.db import SessionLocal, engine
from app.models import ItemFieldChange

SHIRT = {"name": "Classic white shirt", "category": "shirt", "primary_color": "white"}


def new_item(client, headers) -> dict:
    created = client.post("/items", json=SHIRT, headers=headers)
    assert created.status_code == 201, created.text
    return created.json()


def patch(client, headers, item_id, base, **fields):
    return client.patch(f"/items/{item_id}", json={**fields, "base_version": base}, headers=headers)


def change_rows(item_id: str) -> list[tuple[int, str]]:
    with SessionLocal() as db:
        return [(r.version, r.field) for r in db.scalars(
            select(ItemFieldChange).where(ItemFieldChange.item_id == item_id)
            .order_by(ItemFieldChange.version, ItemFieldChange.field))]


def test_a_new_item_has_version_1_everywhere(client, signup):
    headers = signup()
    item = new_item(client, headers)
    assert item["version"] == "0.1"
    assert client.get(f"/items/{item['id']}", headers=headers).json()["version"] == "0.1"
    assert client.get("/items", headers=headers).json()[0]["version"] == "0.1"
    assert change_rows(item["id"]) == []


def test_a_patch_raises_the_version_once_and_records_the_field_names(client, signup):
    headers = signup()
    item = new_item(client, headers)
    done = patch(client, headers, item["id"], "0.1", name="Linen shirt", primary_color="blue")
    assert done.status_code == 200, done.text
    assert done.json()["version"] == "0.2"
    assert done.json()["conflicts"] == []
    assert change_rows(item["id"]) == [(2, "name"), (2, "primary_color")]


def test_a_patch_without_base_version_is_428(client, signup):
    headers = signup()
    item = new_item(client, headers)
    refused = client.patch(f"/items/{item['id']}", json={"name": "x"}, headers=headers)
    assert refused.status_code == 428
    assert refused.json()["detail"] == {"code": "base_version_required"}
    assert client.get(f"/items/{item['id']}", headers=headers).json()["name"] == SHIRT["name"]


@pytest.mark.parametrize("bad", ["1", "0.01", "a.1", "0.1.1", "-0.1", ""])
def test_a_malformed_base_version_is_422(client, signup, bad):
    headers = signup()
    item = new_item(client, headers)
    assert patch(client, headers, item["id"], bad, name="x").status_code == 422


def test_c1_two_devices_change_different_fields(client, signup):
    headers = signup()
    item = new_item(client, headers)
    a = patch(client, headers, item["id"], "0.1", primary_color="black")
    b = patch(client, headers, item["id"], "0.1", name="Evening shirt")
    assert a.json()["version"] == "0.2"
    assert b.status_code == 200
    assert b.json()["version"] == "0.3"
    assert b.json()["conflicts"] == []
    stored = client.get(f"/items/{item['id']}", headers=headers).json()
    assert (stored["name"], stored["primary_color"]) == ("Evening shirt", "black")


def test_c2_two_devices_change_the_same_field_the_last_wins_and_is_told(client, signup):
    headers = signup()
    item = new_item(client, headers)
    patch(client, headers, item["id"], "0.1", name="S")
    b = patch(client, headers, item["id"], "0.1", name="P")
    assert b.status_code == 200
    assert b.json()["name"] == "P"
    assert b.json()["conflicts"] == [{"field": "name", "server_value_replaced": "S", "your_value": "P"}]


def test_c3_the_same_value_is_no_conflict_and_no_new_version(client, signup):
    headers = signup()
    item = new_item(client, headers)
    patch(client, headers, item["id"], "0.1", name="S")
    b = patch(client, headers, item["id"], "0.1", name="S")
    assert b.status_code == 200
    assert b.json()["version"] == "0.2"
    assert b.json()["conflicts"] == []
    assert change_rows(item["id"]) == [(2, "name")]


def test_c4_one_field_in_conflict_and_one_not(client, signup):
    headers = signup()
    item = new_item(client, headers)
    patch(client, headers, item["id"], "0.1", name="S")
    b = patch(client, headers, item["id"], "0.1", name="P", category="jacket")
    body = b.json()
    assert (body["name"], body["category"], body["version"]) == ("P", "jacket", "0.3")
    assert [c["field"] for c in body["conflicts"]] == ["name"]
    assert change_rows(item["id"]) == [(2, "name"), (3, "category"), (3, "name")]


def test_conflict_values_are_shown_as_the_api_shows_them(client, signup):
    headers = signup()
    item = new_item(client, headers)
    patch(client, headers, item["id"], "0.1", purchase_price="12.50", purchase_date="2026-01-02")
    b = patch(client, headers, item["id"], "0.1", purchase_price="20", purchase_date=None)
    conflicts = {c["field"]: c for c in b.json()["conflicts"]}
    assert conflicts["purchase_price"]["server_value_replaced"] == "12.50"
    assert conflicts["purchase_price"]["your_value"] == "20"
    assert conflicts["purchase_date"] == {
        "field": "purchase_date", "server_value_replaced": "2026-01-02", "your_value": None}


def test_c5_changing_an_item_another_device_deleted_is_404(client, signup):
    headers = signup()
    item = new_item(client, headers)
    patch(client, headers, item["id"], "0.1", name="S")
    assert client.delete(f"/items/{item['id']}", headers=headers).status_code == 204
    assert patch(client, headers, item["id"], "0.1", name="P").status_code == 404
    assert change_rows(item["id"]) == []  # gone with the item


@pytest.mark.parametrize("base", ["0.2", "0.0", "0.99"])
def test_c6_a_version_the_item_never_had_is_409(client, signup, base):
    headers = signup()
    item = new_item(client, headers)
    refused = patch(client, headers, item["id"], base, name="P")
    assert refused.status_code == 409
    assert refused.json()["detail"] == {"code": "unknown_version", "version": "0.1"}
    assert client.get(f"/items/{item['id']}", headers=headers).json()["name"] == SHIRT["name"]


def test_c8_a_status_change_the_other_device_made_impossible_is_409(client, signup):
    headers = signup()
    item = new_item(client, headers)
    # Device A donates the item; device B, still on version 1, sets it to laundry.
    donated = client.post("/donations", json={"item_ids": [item["id"]], "recipient_type": "charity"}, headers=headers)
    assert donated.status_code == 201
    refused = patch(client, headers, item["id"], "0.1", status="laundry")
    assert refused.status_code == 409
    stored = client.get(f"/items/{item['id']}", headers=headers).json()
    assert (stored["status"], stored["version"]) == ("donated", "0.2")


def test_a_donation_raises_the_version_and_records_the_status(client, signup):
    headers = signup()
    item = new_item(client, headers)
    client.post("/donations", json={"item_ids": [item["id"]], "recipient_type": "charity"}, headers=headers)
    assert change_rows(item["id"]) == [(2, "status")]


def test_a_status_change_is_a_conflict_like_any_field(client, signup):
    headers = signup()
    item = new_item(client, headers)
    patch(client, headers, item["id"], "0.1", status="laundry")
    b = patch(client, headers, item["id"], "0.1", status="stored")
    assert b.status_code == 200
    assert b.json()["conflicts"] == [{"field": "status", "server_value_replaced": "laundry", "your_value": "stored"}]


def test_a_wear_does_not_change_the_version(client, signup):
    headers = signup()
    item = new_item(client, headers)
    assert client.post(f"/items/{item['id']}/wear", headers=headers).json()["version"] == "0.1"


def test_a_version_from_another_restore_generation_is_refused(client, signup, monkeypatch):
    headers = signup()
    item = new_item(client, headers)
    # The same database after a restore: the deploy raises the generation (decision D-Q1).
    monkeypatch.setattr(item_version, "settings", dataclasses.replace(settings, restore_generation=1))
    assert client.get(f"/items/{item['id']}", headers=headers).json()["version"] == "1.1"
    refused = patch(client, headers, item["id"], "0.1", name="P")  # counter matches, generation does not
    assert refused.status_code == 409
    assert refused.json()["detail"] == {"code": "stale_generation", "version": "1.1"}
    assert patch(client, headers, item["id"], "1.1", name="P").json()["version"] == "1.2"


def test_deleting_the_account_removes_the_change_rows(client, signup):
    headers = signup()
    item = new_item(client, headers)
    patch(client, headers, item["id"], "0.1", name="S")
    assert client.delete("/me", headers=headers).status_code == 204
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(ItemFieldChange)) == 0


def test_the_export_carries_the_version(client, signup):
    headers = signup()
    item = new_item(client, headers)
    patch(client, headers, item["id"], "0.1", name="S")
    exported = client.get("/me/export", headers=headers).json()
    assert [i["version"] for i in exported["items"]] == ["0.2"]


@pytest.mark.skipif(engine.dialect.name != "postgresql", reason="needs PostgreSQL")
def test_c7_fifty_parallel_patches_lose_nothing(client, signup):
    headers = signup()
    item = new_item(client, headers)
    barrier = threading.Barrier(50)
    results: list = [None] * 50

    def run(i: int) -> None:
        barrier.wait()
        results[i] = patch(client, headers, item["id"], "0.1", name=f"name {i}")

    threads = [threading.Thread(target=run, args=(i,)) for i in range(50)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=120)
    assert [r.status_code for r in results] == [200] * 50
    assert sorted(int(r.json()["version"].split(".")[1]) for r in results) == list(range(2, 52))
    # Every write after the first replaced another's name, and said so.
    assert sum(len(r.json()["conflicts"]) for r in results) == 49
    assert client.get(f"/items/{item['id']}", headers=headers).json()["version"] == "0.51"
    assert len(change_rows(item["id"])) == 50
