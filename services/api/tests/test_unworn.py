"""Unworn items (PRD W10; phase 2, part 2f): the setting, the list filter and the dashboard count."""
from datetime import date, datetime, timedelta, timezone

import pytest

from app import clock, unworn
from app.db import SessionLocal
from app.models import Item
from tests.items import patch_item

TODAY = date(2026, 12, 15)


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    monkeypatch.setattr(clock, "now", lambda: datetime(2026, 12, 15, 9, 0, tzinfo=timezone.utc))


def add(client, headers, name, added_days_ago, status="available"):
    item = client.post("/items", json={"name": name, "category": "shirt"}, headers=headers).json()
    with SessionLocal() as db:
        row = db.get(Item, item["id"])
        row.added_at = datetime(2026, 12, 15, 8, 0, tzinfo=timezone.utc) - timedelta(days=added_days_ago)
        db.commit()
    if status != "available":
        assert patch_item(client, item["id"], {"status": status}, headers).status_code == 200
    return item["id"]


def unworn_names(client, headers, **query):
    answer = client.get("/items", params={"unworn": "true", **query}, headers=headers)
    assert answer.status_code == 200
    return [item["name"] for item in answer.json()], int(answer.headers["X-Total-Count"])


def test_the_rule():
    added = datetime(2026, 10, 1, 23, 30, tzinfo=timezone.utc)
    # Never worn: counted from the day it was added, in the account's time zone (Oct 2 in Juba).
    assert unworn.since(None, added, "Africa/Juba") == date(2026, 10, 2)
    assert unworn.since(date(2026, 11, 1), added, "Africa/Juba") == date(2026, 11, 1)
    assert unworn.is_unworn("available", date(2026, 10, 16), added, "UTC", 60, TODAY)
    assert not unworn.is_unworn("available", date(2026, 10, 17), added, "UTC", 60, TODAY)
    assert not unworn.is_unworn("laundry", None, added, "UTC", 60, TODAY)
    assert not unworn.is_unworn("available", None, added, "UTC", 0, TODAY)
    # A time without its zone (SQLite) is UTC.
    assert unworn.since(None, datetime(2026, 10, 1, 23, 30), "Africa/Juba") == date(2026, 10, 2)


def test_the_setting_starts_at_60_and_comes_with_the_others(client, signup):
    headers = signup()
    assert client.get("/me/settings", headers=headers).json() == {
        "locale": "ar", "timezone": "UTC", "unworn_days": 60, "country": None, "version": "0.1"}
    assert client.get("/me", headers=headers).json()["unworn_days"] == 60


def test_the_setting_changes_with_its_version_and_is_checked(client, signup):
    headers = signup()
    changed = client.patch("/me/settings", json={"unworn_days": 30, "base_version": "0.1"}, headers=headers)
    assert changed.status_code == 200
    assert changed.json() == {"locale": "ar", "timezone": "UTC", "unworn_days": 30, "country": None, "version": "0.2",
                              "conflicts": []}
    again = client.patch("/me/settings", json={"unworn_days": 90, "base_version": "0.1"}, headers=headers)
    assert again.json()["conflicts"] == [{"field": "unworn_days", "server_value_replaced": 30, "your_value": 90}]
    assert client.patch("/me", json={"unworn_days": 0}, headers=headers).json()["unworn_days"] == 0
    for wrong in (-1, 366, 1.5, "a"):
        assert client.patch("/me", json={"unworn_days": wrong}, headers=headers).status_code == 422


def test_the_sync_carries_it(client, signup):
    headers = signup()
    client.patch("/me", json={"unworn_days": 14}, headers=headers)
    changes = client.get("/sync", headers=headers).json()["changes"]
    settings = [c["settings"] for c in changes if c["type"] == "settings"]
    assert settings[0]["unworn_days"] == 14


def test_the_list_and_the_count(client, signup):
    headers = signup()
    client.patch("/me", json={"timezone": "Africa/Juba"}, headers=headers)
    add(client, headers, "Old shirt", 90)
    add(client, headers, "New shirt", 10)
    worn = add(client, headers, "Worn lately", 200)
    add(client, headers, "In the laundry", 200, status="laundry")
    assert client.post(f"/items/{worn}/wear", json={"worn_on": "2026-12-01"}, headers=headers).status_code in (200, 201)
    edge = add(client, headers, "Worn 60 days ago", 300)
    client.post(f"/items/{edge}/wear", json={"worn_on": str(TODAY - timedelta(days=60))}, headers=headers)

    assert unworn_names(client, headers) == (["Worn 60 days ago", "Old shirt"], 2)
    assert unworn_names(client, headers, limit=1, offset=1) == (["Old shirt"], 2)
    assert unworn_names(client, headers, category="shoes") == ([], 0)
    dashboard = client.get("/me/dashboard", headers=headers).json()
    assert (dashboard["unworn_items"], dashboard["unworn_days"]) == (2, 60)

    client.patch("/me", json={"unworn_days": 0}, headers=headers)
    assert unworn_names(client, headers) == ([], 0)
    assert client.get("/me/dashboard", headers=headers).json()["unworn_items"] == 0


def test_the_export_has_the_setting(client, signup):
    headers = signup()
    assert client.get("/me/export", headers=headers).json()["user"]["unworn_days"] == 60
