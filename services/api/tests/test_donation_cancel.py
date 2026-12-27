"""Taking a donation back within 24 hours (Ali, 2026-12-27)."""
from datetime import timedelta

from app import clock

SHIRT = {"name": "White shirt", "category": "shirt"}


def _donate(client, headers, *item_ids):
    answer = client.post("/donations", json={"item_ids": list(item_ids), "recipient_type": "charity"}, headers=headers)
    assert answer.status_code == 201
    return answer.json()


def test_cancel_returns_each_item_to_its_status_and_forgets_the_donation(client, signup):
    headers = signup()
    shirt = client.post("/items", json=SHIRT, headers=headers).json()["id"]
    coat = client.post("/items", json={"name": "Coat", "category": "coat", "status": "stored"}, headers=headers).json()["id"]
    donation = _donate(client, headers, shirt, coat)
    assert donation["cancellable_until"] > donation["confirmed_at"]
    before = client.get(f"/items/{shirt}", headers=headers).json()["version"]

    answer = client.post(f"/donations/{donation['id']}/cancel", headers=headers)
    assert answer.status_code == 200
    assert {i["id"]: i["status"] for i in answer.json()} == {shirt: "available", coat: "stored"}
    assert client.get(f"/items/{coat}", headers=headers).json()["status"] == "stored"
    # The version moved, so other devices see the change (step D1).
    assert client.get(f"/items/{shirt}", headers=headers).json()["version"] != before
    history = client.get(f"/items/{shirt}/history", headers=headers).json()
    assert [(h["from_status"], h["to_status"], h["reason"]) for h in history][-2:] == [
        ("available", "donated", "donation"), ("donated", "available", "donation_cancelled")]
    assert client.get("/donations", headers=headers).json() == []
    # It can be donated again, and worn meanwhile.
    assert client.post(f"/items/{shirt}/wear", headers=headers).status_code == 200
    _donate(client, headers, shirt)


def test_after_24_hours_the_donation_stays(client, signup, monkeypatch):
    headers = signup()
    shirt = client.post("/items", json=SHIRT, headers=headers).json()["id"]
    donation = _donate(client, headers, shirt)
    start = clock.now()
    monkeypatch.setattr(clock, "now", lambda: start + timedelta(hours=24, seconds=1))
    answer = client.post(f"/donations/{donation['id']}/cancel", headers=headers)
    assert answer.status_code == 409
    assert answer.json()["detail"]["code"] == "undo_window_passed"
    assert client.get(f"/items/{shirt}", headers=headers).json()["status"] == "donated"
    assert len(client.get("/donations", headers=headers).json()) == 1


def test_cancel_just_before_the_deadline_works(client, signup, monkeypatch):
    headers = signup()
    shirt = client.post("/items", json=SHIRT, headers=headers).json()["id"]
    donation = _donate(client, headers, shirt)
    start = clock.now()
    monkeypatch.setattr(clock, "now", lambda: start + timedelta(hours=23, minutes=59))
    assert client.post(f"/donations/{donation['id']}/cancel", headers=headers).status_code == 200


def test_someone_elses_or_an_unknown_donation_is_not_found(client, signup):
    owner = signup("owner@example.com")
    other = signup("other@example.com")
    shirt = client.post("/items", json=SHIRT, headers=owner).json()["id"]
    donation = _donate(client, owner, shirt)
    assert client.post(f"/donations/{donation['id']}/cancel", headers=other).status_code == 404
    assert client.post("/donations/nope/cancel", headers=owner).status_code == 404
    assert client.post(f"/donations/{donation['id']}/cancel", headers=owner).status_code == 200
    # Twice: the donation is gone.
    assert client.post(f"/donations/{donation['id']}/cancel", headers=owner).status_code == 404


def test_a_deleted_item_is_left_out(client, signup):
    headers = signup()
    shirt = client.post("/items", json=SHIRT, headers=headers).json()["id"]
    coat = client.post("/items", json={"name": "Coat", "category": "coat"}, headers=headers).json()["id"]
    donation = _donate(client, headers, shirt, coat)
    assert client.delete(f"/items/{coat}", headers=headers).status_code in (200, 204)
    answer = client.post(f"/donations/{donation['id']}/cancel", headers=headers)
    assert [i["id"] for i in answer.json()] == [shirt]
