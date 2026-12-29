"""DELETE /items/{id}/wear/{day}: take back a wear recorded by mistake."""
from datetime import datetime, timezone

import pytest

from app import clock
from tests.items import patch_item
from tests.test_sync import pull_all


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    monkeypatch.setattr(clock, "now", lambda: datetime(2026, 12, 26, 9, 0, tzinfo=timezone.utc))


def add(client, headers):
    return client.post("/items", json={"name": "Shirt", "category": "shirt", "purchase_price": "40.00",
                                       "currency": "USD"}, headers=headers).json()["id"]


def wear(client, headers, item_id, day):
    return client.post(f"/items/{item_id}/wear", json={"worn_on": day}, headers=headers).json()


def undo(client, headers, item_id, day):
    return client.delete(f"/items/{item_id}/wear/{day}", headers=headers)


def test_the_count_the_last_day_and_the_cost_go_back(client, signup):
    headers = signup()
    item_id = add(client, headers)
    wear(client, headers, item_id, "2026-12-20")
    before = wear(client, headers, item_id, "2026-12-10")
    assert (before["wear_count"], before["last_worn_at"]) == (2, "2026-12-20")
    wear(client, headers, item_id, "2026-12-26")
    after = undo(client, headers, item_id, "2026-12-26")
    assert after.status_code == 200
    same = ("wear_count", "last_worn_at", "cost_per_wear")
    assert [after.json()[k] for k in same] == [before[k] for k in same]
    # It can be worn again on the same day.
    assert wear(client, headers, item_id, "2026-12-26")["wear_count"] == 3


def test_the_only_wear_leaves_the_item_never_worn_and_twice_is_safe(client, signup):
    headers = signup()
    item_id = add(client, headers)
    wear(client, headers, item_id, "2026-12-26")
    for _ in range(2):
        item = undo(client, headers, item_id, "2026-12-26").json()
        assert (item["wear_count"], item["last_worn_at"], item["cost_per_wear"]) == (0, None, None)


def test_only_the_latest_day(client, signup):
    headers = signup()
    item_id = add(client, headers)
    wear(client, headers, item_id, "2026-12-20")
    wear(client, headers, item_id, "2026-12-26")
    refused = undo(client, headers, item_id, "2026-12-20")
    assert refused.status_code == 409
    assert refused.json()["detail"]["code"] == "not_latest_wear"
    assert client.get(f"/items/{item_id}", headers=headers).json()["wear_count"] == 2
    assert undo(client, headers, item_id, "2026-12-21").json()["wear_count"] == 2  # nothing recorded that day
    assert undo(client, headers, item_id, "yesterday").status_code == 422


def test_it_works_after_the_item_went_to_the_laundry(client, signup):
    headers = signup()
    item_id = add(client, headers)
    wear(client, headers, item_id, "2026-12-26")
    assert patch_item(client, item_id, {"status": "laundry"}, headers).status_code == 200
    item = undo(client, headers, item_id, "2026-12-26").json()
    assert (item["status"], item["wear_count"]) == ("laundry", 0)


def test_someone_elses_item_is_404(client, signup):
    owner, other = signup(), signup("other@example.com")
    item_id = add(client, owner)
    wear(client, owner, item_id, "2026-12-26")
    assert undo(client, other, item_id, "2026-12-26").status_code == 404
    assert client.get(f"/items/{item_id}", headers=owner).json()["wear_count"] == 1


def test_the_sync_sends_the_item_again_and_a_full_one_has_no_wear(client, signup):
    headers = signup()
    item_id = add(client, headers)
    wear(client, headers, item_id, "2026-12-26")
    _, cursor, _ = pull_all(client, headers)
    undo(client, headers, item_id, "2026-12-26")
    changes, cursor, _ = pull_all(client, headers, cursor)
    assert [(c["type"], c["item"]["wear_count"], c["item"]["last_worn_at"]) for c in changes] == [("item", 0, None)]
    undo(client, headers, item_id, "2026-12-26")  # nothing left: no new change
    assert pull_all(client, headers, cursor)[0] == []
    assert [c["type"] for c in pull_all(client, headers)[0]] == ["item"]
