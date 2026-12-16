"""Seller ratings after a completed order, and reports on listings that reviewers decide (M7, X1;
phase 4d, docs/proposals/phase-4-market.md)."""
import pytest

from tests.test_conversations import published
from tests.test_market import REVIEWER, item_status, market_open, signup  # noqa: F401
from tests.test_orders import act, order


@pytest.fixture
def people(client, signup, market_open):  # noqa: F811
    return signup("seller@example.com"), signup("buyer@example.com"), signup(REVIEWER)


def sold(client, seller, buyer, reviewer, **fields):
    listing_id, item_id = published(client, seller, reviewer, **fields)
    made = order(client, buyer, listing_id)
    act(client, seller, made["id"], "accept")
    act(client, seller, made["id"], "complete")
    return made["id"]


def rate(client, headers, order_id, stars, comment=None):
    return client.put(f"/orders/{order_id}/rating", json={"stars": stars, "comment": comment}, headers=headers)


def report(client, headers, listing_id, reason="fraud", details=None):
    return client.post(f"/listings/{listing_id}/report", json={"reason": reason, "details": details}, headers=headers)


def test_ratings_and_reports_are_closed_with_the_market(client, signup):
    headers = signup()
    assert client.put("/orders/x/rating", json={"stars": 5}, headers=headers).status_code == 404
    assert client.post("/listings/x/report", json={"reason": "other"}, headers=headers).status_code == 404
    assert client.get("/admin/reports", headers=headers).status_code == 404


def test_the_buyer_rates_the_seller_and_others_see_only_the_average(client, people, signup):
    seller, buyer, reviewer = people
    first = sold(client, seller, buyer, reviewer, title="Thobe one")
    second_buyer = signup("second@example.com")
    second = sold(client, seller, second_buyer, reviewer, title="Thobe two")

    rated = rate(client, buyer, first, 5, "  Exactly as described  ")
    assert rated.status_code == 200
    assert rated.json()["rating"]["stars"] == 5 and rated.json()["rating"]["comment"] == "Exactly as described"
    assert rate(client, second_buyer, second, 4).status_code == 200

    on_sale, _ = published(client, seller, reviewer, title="Thobe three")
    shown = client.get(f"/listings/{on_sale}", headers=signup("visitor@example.com")).json()
    assert shown["seller_rating"] == "4.5" and shown["seller_ratings"] == 2
    assert "Exactly as described" not in str(shown)
    # The seller sees the order, but not the buyer's comment on it.
    as_seller = client.get("/orders", params={"role": "seller"}, headers=seller).json()
    assert len(as_seller) == 2 and all(o["rating"] is None for o in as_seller)

    # The buyer changes the rating, then takes it back.
    assert rate(client, buyer, first, 3).json()["rating"]["stars"] == 3
    assert client.get(f"/listings/{on_sale}", headers=buyer).json()["seller_rating"] == "3.5"
    assert client.delete(f"/orders/{first}/rating", headers=buyer).status_code == 204
    assert client.delete(f"/orders/{first}/rating", headers=buyer).status_code == 404
    shown = client.get(f"/listings/{on_sale}", headers=buyer).json()
    assert shown["seller_rating"] == "4.0" and shown["seller_ratings"] == 1


def test_only_the_buyer_of_a_completed_order_rates_with_one_to_five_stars(client, people):
    seller, buyer, reviewer = people
    listing_id, _ = published(client, seller, reviewer)
    made = order(client, buyer, listing_id)
    assert rate(client, buyer, made["id"], 5).status_code == 409
    act(client, seller, made["id"], "accept")
    act(client, seller, made["id"], "complete")
    assert rate(client, seller, made["id"], 5).status_code == 403
    assert rate(client, buyer, made["id"], 0).status_code == 422
    assert rate(client, buyer, made["id"], 6).status_code == 422
    assert rate(client, buyer, made["id"], 5, "x" * 301).status_code == 422
    assert rate(client, buyer, made["id"], 5).status_code == 200
    assert rate(client, buyer, "missing", 5).status_code == 404


def test_a_report_dismissed_leaves_the_listing_as_it_was(client, people, signup):
    seller, buyer, reviewer = people
    listing_id, _ = published(client, seller, reviewer)
    made = report(client, buyer, listing_id, "duplicate", "  Same as another one  ")
    assert made.status_code == 201
    assert made.json()["status"] == "open" and made.json()["details"] == "Same as another one"
    assert client.get(f"/listings/{listing_id}", headers=buyer).json()["reported"] is True
    assert report(client, buyer, listing_id).status_code == 409
    assert report(client, seller, listing_id).status_code == 409
    assert report(client, buyer, "missing").status_code == 404
    assert report(client, buyer, listing_id, "spam").status_code == 422

    assert client.get("/admin/reports", headers=buyer).status_code == 403
    [waiting] = client.get("/admin/reports", headers=reviewer).json()
    assert waiting["listing"]["id"] == listing_id and waiting["reason"] == "duplicate"
    assert "buyer@example.com" not in str(waiting)

    assert client.post(f"/admin/reports/{waiting['id']}", json={"result": "dismiss"},
                       headers=buyer).status_code == 403
    decided = client.post(f"/admin/reports/{waiting['id']}", json={"result": "dismiss"}, headers=reviewer)
    assert decided.status_code == 200 and decided.json()["status"] == "dismissed"
    assert client.get("/admin/reports", headers=reviewer).json() == []
    assert client.get(f"/listings/{listing_id}", headers=seller).json()["review_status"] == "published"
    assert client.post(f"/admin/reports/{waiting['id']}", json={"result": "dismiss"},
                       headers=reviewer).status_code == 409


def test_removing_a_reported_listing_ends_it_for_everyone(client, people, signup):
    seller, buyer, reviewer = people
    other = signup("other@example.com")
    listing_id, item_id = published(client, seller, reviewer)
    made = order(client, buyer, listing_id)
    act(client, seller, made["id"], "accept")
    first = report(client, buyer, listing_id, "fraud").json()
    second = report(client, other, listing_id, "offensive").json()

    url = f"/admin/reports/{first['id']}"
    assert client.post(url, json={"result": "remove"}, headers=reviewer).status_code == 422
    removed = client.post(url, json={"result": "remove", "reason": "Misleading price"}, headers=reviewer)
    assert removed.status_code == 200 and removed.json()["status"] == "upheld"

    mine = client.get(f"/listings/{listing_id}", headers=seller).json()
    assert mine["review_status"] == "removed" and mine["reject_reason"] == "Misleading price"
    assert client.get(f"/listings/{listing_id}", headers=buyer).status_code == 404
    assert item_status(client, seller, item_id) == "available"
    ended = client.get(f"/orders/{made['id']}", headers=buyer).json()
    assert ended["status"] == "cancelled" and ended["cancelled_by"] == "market"
    assert client.get("/admin/reports", headers=reviewer).json() == []
    exported = client.get("/me/export", headers=other).json()["listing_reports"]
    assert [(r["listing_id"], r["status"]) for r in exported] == [(listing_id, "upheld")]
    assert client.post(f"/admin/reports/{second['id']}", json={"result": "remove", "reason": "again"},
                       headers=reviewer).status_code == 409
    # A removed listing cannot be withdrawn or brought back by its seller.
    assert client.post(f"/listings/{listing_id}/withdraw", headers=seller).status_code == 409


def test_ratings_and_reports_go_with_the_accounts_and_are_in_the_export(client, people):
    seller, buyer, reviewer = people
    order_id = sold(client, seller, buyer, reviewer)
    rate(client, buyer, order_id, 4, "Good")
    given = client.get("/me/export", headers=buyer).json()["ratings_given"]
    received = client.get("/me/export", headers=seller).json()["ratings_received"]
    assert [(r["order_id"], r["stars"], r["comment"]) for r in given] == [(order_id, 4, "Good")]
    assert [(r["order_id"], r["stars"]) for r in received] == [(order_id, 4)]
    assert client.delete("/me", headers=buyer).status_code == 204
    on_sale, _ = published(client, seller, reviewer, title="Another")
    assert client.get(f"/listings/{on_sale}", headers=seller).json()["seller_ratings"] == 0
