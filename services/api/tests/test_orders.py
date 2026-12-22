"""Orders on market listings, with no payment in the app (M6; phase 4d,
docs/proposals/phase-4-market.md): request, accept, decline, cancel and complete, and the sold
item that stays in the wardrobe's history (Ali's D4-Q4)."""
import pytest

from app import ledger_store
from tests.items import patch_item
from tests.test_conversations import published, start
from tests.test_market import REVIEWER, item_status, market_open, signup  # noqa: F401


@pytest.fixture
def people(client, signup, market_open):  # noqa: F811
    return signup("seller@example.com"), signup("buyer@example.com"), signup(REVIEWER)


def order(client, headers, listing_id, note=None):
    answer = client.post("/orders", json={"listing_id": listing_id, "note": note}, headers=headers)
    assert answer.status_code == 201, answer.text
    return answer.json()


def act(client, headers, order_id, action, expect=200):
    answer = client.post(f"/orders/{order_id}/{action}", headers=headers)
    assert answer.status_code == expect, answer.text
    return answer.json()


def listing(client, headers, listing_id):
    return client.get(f"/listings/{listing_id}", headers=headers)


def test_orders_are_closed_with_the_market(client, signup):
    headers = signup()
    assert client.get("/orders", headers=headers).status_code == 404
    assert client.post("/orders", json={"listing_id": "x"}, headers=headers).status_code == 404


def test_a_sale_from_request_to_completion(client, people):
    seller, buyer, reviewer = people
    listing_id, item_id = published(client, seller, reviewer)
    requested = order(client, buyer, listing_id, "  Can I pick it up on Friday?  ")
    assert requested["status"] == "requested" and requested["role"] == "buyer"
    assert requested["note"] == "Can I pick it up on Friday?"
    assert (requested["title"], requested["price"], requested["currency"]) == ("White jalabiya, worn twice", "25.50", "USD")

    [seen] = client.get("/orders", params={"role": "seller"}, headers=seller).json()
    assert seen["id"] == requested["id"] and seen["role"] == "seller"
    assert "buyer@example.com" not in str(seen)

    accepted = act(client, seller, requested["id"], "accept")
    assert accepted["status"] == "accepted"
    # Reserved: out of search, still to be seen by id, and the item is still for sale.
    assert client.get("/listings", headers=buyer).json() == []
    assert listing(client, buyer, listing_id).json()["reserved"] is True
    assert listing(client, seller, listing_id).json()["review_status"] == "reserved"
    assert item_status(client, seller, item_id) == "for_sale"

    completed = act(client, seller, requested["id"], "complete")
    assert completed["status"] == "completed"
    assert listing(client, seller, listing_id).json()["review_status"] == "sold"
    assert listing(client, buyer, listing_id).status_code == 404
    # The sold item stays in the history, out of the wardrobe's counts, and can be deleted.
    assert item_status(client, seller, item_id) == "sold"
    last = client.get(f"/items/{item_id}/history", headers=seller).json()[-1]
    assert (last["from_status"], last["to_status"], last["reason"], last["ref_id"]) == \
        ("for_sale", "sold", "sale", requested["id"])
    dashboard = client.get("/me/dashboard", headers=seller).json()
    assert dashboard["active_items"] == 0 and dashboard["by_status"] == {"sold": 1}
    refused = patch_item(client, item_id, {"status": "available"}, seller)
    assert refused.status_code == 409 and "sold" in refused.text
    assert client.delete(f"/items/{item_id}", headers=seller).status_code == 204
    # The order still reads for both, with the price it was made at.
    for headers in (buyer, seller):
        [kept] = client.get("/orders", headers=headers).json()
        assert kept["status"] == "completed" and kept["listing_id"] is None and kept["price"] == "25.50"


def test_completing_a_sale_declines_the_other_waiting_requests(client, people, signup):
    seller, buyer, reviewer = people
    other = signup("other@example.com")
    listing_id, _ = published(client, seller, reviewer)
    first, second = order(client, buyer, listing_id), order(client, other, listing_id)
    act(client, seller, first["id"], "accept")
    # While reserved, nobody else can order it, and a second request cannot be accepted.
    assert client.post("/orders", json={"listing_id": listing_id}, headers=signup("third@example.com")).status_code == 409
    act(client, seller, second["id"], "accept", expect=409)
    act(client, seller, first["id"], "complete")
    assert client.get(f"/orders/{second['id']}", headers=other).json()["status"] == "declined"


def test_cancelling_an_accepted_order_publishes_the_listing_again(client, people):
    seller, buyer, reviewer = people
    listing_id, _ = published(client, seller, reviewer)
    first = order(client, buyer, listing_id)
    act(client, seller, first["id"], "accept")
    cancelled = act(client, buyer, first["id"], "cancel")
    assert cancelled["status"] == "cancelled" and cancelled["cancelled_by"] == "buyer"
    assert listing(client, seller, listing_id).json()["review_status"] == "published"
    assert [found["id"] for found in client.get("/listings", headers=buyer).json()] == [listing_id]
    # The buyer may ask again once the first order has ended.
    again = order(client, buyer, listing_id)
    seller_cancel = act(client, seller, again["id"], "cancel")
    assert seller_cancel["cancelled_by"] == "seller"
    act(client, seller, again["id"], "cancel", expect=409)


def test_each_side_does_only_its_own_steps(client, people, signup):
    seller, buyer, reviewer = people
    listing_id, _ = published(client, seller, reviewer)
    requested = order(client, buyer, listing_id)
    for action in ("accept", "decline", "complete"):
        act(client, buyer, requested["id"], action, expect=403)
    act(client, seller, requested["id"], "complete", expect=409)
    outsider = signup("other@example.com")
    assert client.get(f"/orders/{requested['id']}", headers=outsider).status_code == 404
    act(client, outsider, requested["id"], "cancel", expect=404)
    declined = act(client, seller, requested["id"], "decline")
    assert declined["status"] == "declined"
    act(client, seller, requested["id"], "accept", expect=409)


def test_who_may_order_what(client, people):
    seller, buyer, reviewer = people
    listing_id, _ = published(client, seller, reviewer)
    assert client.post("/orders", json={"listing_id": listing_id}, headers=seller).status_code == 409
    order(client, buyer, listing_id)
    assert client.post("/orders", json={"listing_id": listing_id}, headers=buyer).status_code == 409
    assert client.post("/orders", json={"listing_id": "missing"}, headers=buyer).status_code == 404
    assert client.post("/orders", json={"listing_id": listing_id, "note": "x" * 301},
                       headers=buyer).status_code == 422


def test_withdrawing_a_listing_cancels_its_open_orders(client, people, signup):
    seller, buyer, reviewer = people
    other = signup("other@example.com")
    listing_id, item_id = published(client, seller, reviewer)
    first, second = order(client, buyer, listing_id), order(client, other, listing_id)
    act(client, seller, first["id"], "accept")
    assert client.post(f"/listings/{listing_id}/withdraw", headers=seller).status_code == 200
    for headers, made in ((buyer, first), (other, second)):
        ended = client.get(f"/orders/{made['id']}", headers=headers).json()
        assert ended["status"] == "cancelled" and ended["cancelled_by"] == "seller"
    assert item_status(client, seller, item_id) == "available"


def test_a_conversation_stays_open_while_the_listing_is_reserved_and_closes_once_sold(client, people):
    seller, buyer, reviewer = people
    listing_id, _ = published(client, seller, reviewer)
    conversation = start(client, buyer, listing_id)
    made = order(client, buyer, listing_id)
    act(client, seller, made["id"], "accept")
    url = f"/conversations/{conversation['id']}/messages"
    assert client.post(url, json={"body": "When can you come?"}, headers=seller).status_code == 201
    act(client, seller, made["id"], "complete")
    assert client.post(url, json={"body": "Thanks!"}, headers=buyer).status_code == 409


def test_orders_go_with_either_account_and_are_in_the_export(client, people):
    seller, buyer, reviewer = people
    listing_id, _ = published(client, seller, reviewer)
    made = order(client, buyer, listing_id, "Friday?")
    exported = client.get("/me/export", headers=seller).json()["orders"]
    assert [(o["id"], o["role"], o["status"], o["note"]) for o in exported] == [(made["id"], "seller", "requested",
                                                                               "Friday?")]
    assert client.delete("/me", headers=buyer).status_code == 204
    assert client.get("/orders", headers=seller).json() == []


def test_deleting_the_item_cancels_its_open_orders(client, people, signup):  # noqa: F811
    """Phase 4h: an order never waits on a listing that is gone."""
    seller, buyer, reviewer = people
    second = signup("second@example.com")
    listing_id, item_id = published(client, seller, reviewer)
    accepted, waiting = order(client, buyer, listing_id), order(client, second, listing_id)
    act(client, seller, accepted["id"], "accept")

    assert client.delete(f"/items/{item_id}", headers=seller).status_code == 204
    for headers, placed in ((buyer, accepted), (second, waiting)):
        seen = client.get(f"/orders/{placed['id']}", headers=headers).json()
        assert (seen["status"], seen["cancelled_by"], seen["listing_id"]) == ("cancelled", "seller", None)


def test_deleting_the_item_leaves_ended_orders_as_they_ended(client, people, signup):  # noqa: F811
    seller, buyer, reviewer = people
    second = signup("second@example.com")
    listing_id, item_id = published(client, seller, reviewer)
    declined, sold = order(client, buyer, listing_id), order(client, second, listing_id)
    act(client, seller, declined["id"], "decline")
    act(client, seller, sold["id"], "accept")
    act(client, seller, sold["id"], "complete")

    assert client.delete(f"/items/{item_id}", headers=seller).status_code == 204
    assert client.get(f"/orders/{declined['id']}", headers=buyer).json()["status"] == "declined"
    assert client.get(f"/orders/{sold['id']}", headers=second).json()["status"] == "completed"


def test_a_refused_deletion_leaves_the_orders_open(client, people, monkeypatch):
    """The ledger is down: nothing is deleted, so nothing is cancelled."""
    seller, buyer, reviewer = people
    listing_id, item_id = published(client, seller, reviewer)
    placed = order(client, buyer, listing_id)

    def down(*_args):
        raise ledger_store.LedgerUnavailable("down")

    monkeypatch.setattr(ledger_store, "write_entry", down)
    assert client.delete(f"/items/{item_id}", headers=seller).status_code == 503
    assert client.get(f"/orders/{placed['id']}", headers=buyer).json()["status"] == "requested"
