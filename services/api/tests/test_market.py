"""The market (PRD 4.7; phase 4, docs/proposals/phase-4-market.md): listings from wardrobe items,
the publishing cycle, search, and the market staying closed until the server opens it."""
import dataclasses
import uuid

import pytest

from app import config
from app.db import SessionLocal
from app.models import ListingReview
from tests.items import patch_item
from tests.test_photos import make_image

REVIEWER = "reviewer@example.com"


@pytest.fixture
def market_open(monkeypatch):
    monkeypatch.setattr(config, "settings",
                        dataclasses.replace(config.settings, market_open=True, market_reviewers=(REVIEWER,)))


@pytest.fixture
def signup(signup, client):
    """In the market's tests every account is in South Sudan, unless a test names another country
    or none (phase 4e: the market works in each person's own country)."""

    def _signup(email: str = "user@example.com", password: str = "correct-horse", country: str | None = "SS"):
        headers = signup(email, password)
        if country:
            assert client.patch("/me", json={"country": country}, headers=headers).status_code == 200
        return headers

    return _signup


def add_item(client, headers, name="White jalabiya", category="جلابية", colour="أبيض"):
    answer = client.post("/items", json={"name": name, "category": category, "primary_color": colour},
                         headers=headers)
    assert answer.status_code == 201, answer.text
    return answer.json()["id"]


def listing_body(item_id, **fields):
    return {"item_id": item_id, "title": "White jalabiya, worn twice", "price": "25.50", "currency": "usd",
            "size": "L", "kind": "used", **fields}


def list_item(client, headers, item_id, **fields):
    answer = client.post("/listings", json=listing_body(item_id, **fields), headers=headers)
    assert answer.status_code == 201, answer.text
    return answer.json()


def item_status(client, headers, item_id):
    return client.get(f"/items/{item_id}", headers=headers).json()["status"]


def publish(client, seller, reviewer, listing_id):
    assert client.post(f"/admin/reviews/{listing_id}", json={"result": "approve"}, headers=reviewer).status_code == 200
    answer = client.post(f"/listings/{listing_id}/confirm", headers=seller)
    assert answer.status_code == 200, answer.text
    return answer.json()


def test_the_market_is_closed_unless_the_server_opens_it(client, signup):
    headers = signup()
    item_id = add_item(client, headers)
    assert client.get("/listings", headers=headers).status_code == 404
    assert client.post("/listings", json=listing_body(item_id), headers=headers).status_code == 404
    assert client.get("/admin/reviews", headers=headers).status_code == 404
    assert item_status(client, headers, item_id) == "available"
    # The one market path that answers while closed, so the apps can ask without a failed request.
    assert client.get("/market", headers=headers).json() == {"open": False, "reviewer": False, "reports": False, "country": "SS"}


def test_the_market_status_says_who_reviews(client, signup, market_open):
    seller, reviewer = signup("seller@example.com"), signup(REVIEWER)
    assert client.get("/market", headers=seller).json() == {"open": True, "reviewer": False, "reports": False, "country": "SS"}
    assert client.get("/market", headers=reviewer).json() == {"open": True, "reviewer": True, "reports": True, "country": "SS"}
    assert client.get("/market").status_code == 401


def test_a_listing_goes_through_every_step_and_is_then_seen_by_others(client, signup, market_open):
    seller, buyer, reviewer = signup("seller@example.com"), signup("buyer@example.com"), signup(REVIEWER)
    item_id = add_item(client, seller)
    listing = list_item(client, seller, item_id)
    assert listing["review_status"] == "auto_checked" and listing["mine"] is True
    assert listing["currency"] == "USD" and listing["price"] == "25.50"
    assert listing["type"] == "jalabiya" and listing["colour"] == "white"
    assert item_status(client, seller, item_id) == "for_sale"
    # Nobody else sees it before it is published.
    assert client.get(f"/listings/{listing['id']}", headers=buyer).status_code == 404
    assert client.get("/listings", headers=buyer).json() == []
    # It cannot be confirmed before the review.
    assert client.post(f"/listings/{listing['id']}/confirm", headers=seller).status_code == 409

    waiting = client.get("/admin/reviews", headers=reviewer).json()
    assert [row["id"] for row in waiting] == [listing["id"]] and waiting[0]["review_status"] == "auto_checked"
    approved = client.post(f"/admin/reviews/{listing['id']}", json={"result": "approve"}, headers=reviewer).json()
    assert approved["review_status"] == "content_reviewed"
    assert client.get("/listings", headers=buyer).json() == []
    # The buyer cannot confirm someone else's listing.
    assert client.post(f"/listings/{listing['id']}/confirm", headers=buyer).status_code == 404

    published = client.post(f"/listings/{listing['id']}/confirm", headers=seller).json()
    assert published["review_status"] == "published" and published["published_at"]
    seen = client.get("/listings", headers=buyer)
    assert seen.headers["X-Total-Count"] == "1"
    (row,) = seen.json()
    assert row["id"] == listing["id"] and row["mine"] is False
    # The buyer learns nothing of the seller or the item.
    assert row["item_id"] is None and row["review_status"] is None and row["reject_reason"] is None
    assert client.get(f"/listings/{listing['id']}", headers=buyer).json()["title"] == "White jalabiya, worn twice"
    with SessionLocal() as db:
        steps = [(r.step, r.result) for r in db.query(ListingReview).order_by(ListingReview.created_at)]
    assert sorted(steps) == sorted([("auto_check", "passed"), ("content_review", "passed"),
                                    ("seller_confirm", "confirmed")])


def test_an_item_the_automatic_check_cannot_vouch_for_goes_to_a_reviewer(client, signup, market_open):
    """Phase 4g: never rejected by the machine. It waits for a person, flagged, with the type its
    seller typed; only the reviewer rejects, with a reason the seller sees."""
    seller, reviewer, buyer = signup("seller@example.com"), signup(REVIEWER), signup("buyer@example.com")
    item_id = add_item(client, seller, name="Laptop", category="Electronics", colour=None)
    listing = list_item(client, seller, item_id)
    assert listing["review_status"] == "auto_checked" and listing["reject_reason"] is None
    assert listing["auto_flagged"] is True and listing["typed_type"] == "Electronics" and listing["type"] == "other"
    assert item_status(client, seller, item_id) == "for_sale"
    waiting = client.get("/admin/reviews", headers=reviewer).json()
    assert [(row["id"], row["auto_flagged"], row["typed_type"]) for row in waiting] == [
        (listing["id"], True, "Electronics")]
    with SessionLocal() as db:
        step = db.query(ListingReview).filter_by(listing_id=listing["id"]).one()
    assert (step.step, step.result) == ("auto_check", "flagged") and "quick-pick" in step.reason
    answer = client.post(f"/admin/reviews/{listing['id']}", json={"result": "reject", "reason": "Not clothing"},
                         headers=reviewer).json()
    assert answer["review_status"] == "rejected" and answer["reject_reason"] == "Not clothing"
    assert item_status(client, seller, item_id) == "available"

    # A flagged item that is clothing after all is approved and published like any other; others
    # never see the flag or the typed type.
    other = add_item(client, seller, name="Sudanese thobe", category="ثوب سوداني")
    published = publish(client, seller, reviewer, list_item(client, seller, other)["id"])
    assert published["type"] == "other"
    seen = client.get(f"/listings/{published['id']}", headers=buyer).json()
    assert seen["auto_flagged"] is False and seen["typed_type"] is None

    # An item whose type is on the list passes unflagged.
    shirt = list_item(client, seller, add_item(client, seller, name="Shirt", category="Shirt"))
    assert shirt["auto_flagged"] is False and shirt["typed_type"] is None and shirt["type"] == "shirt"


def test_a_rejected_or_withdrawn_listing_gives_its_item_back(client, signup, market_open):
    seller, reviewer = signup("seller@example.com"), signup(REVIEWER)
    first, second = add_item(client, seller), add_item(client, seller, name="Abaya", category="عباية")
    rejected = list_item(client, seller, first)
    assert client.post(f"/admin/reviews/{rejected['id']}", json={"result": "reject"},
                       headers=reviewer).status_code == 422  # a rejection needs a reason
    answer = client.post(f"/admin/reviews/{rejected['id']}", json={"result": "reject", "reason": "Photo is blurry"},
                         headers=reviewer).json()
    assert answer["review_status"] == "rejected" and answer["reject_reason"] == "Photo is blurry"
    assert item_status(client, seller, first) == "available"
    assert client.get("/listings/mine", headers=seller).json()[0]["reject_reason"] == "Photo is blurry"
    assert client.post(f"/admin/reviews/{rejected['id']}", json={"result": "approve"},
                       headers=reviewer).status_code == 409

    published = publish(client, seller, reviewer, list_item(client, seller, second)["id"])
    withdrawn = client.post(f"/listings/{published['id']}/withdraw", headers=seller).json()
    assert withdrawn["review_status"] == "withdrawn"
    assert item_status(client, seller, second) == "available"
    assert client.post(f"/listings/{published['id']}/withdraw", headers=seller).status_code == 409
    assert client.get("/listings", headers=reviewer).json() == []


def test_an_item_for_sale_cannot_be_listed_again_donated_or_moved_by_hand(client, signup, market_open):
    seller = signup()
    item_id = add_item(client, seller)
    list_item(client, seller, item_id)
    assert client.post("/listings", json=listing_body(item_id), headers=seller).status_code == 409
    assert client.post("/donations", json={"item_ids": [item_id], "recipient_type": "person"},
                       headers=seller).status_code == 409
    assert patch_item(client, item_id, {"status": "laundry"}, seller).status_code == 409
    # It also leaves the stylist, which takes available items only.
    assert client.get("/outfits/today", headers=seller).json()["outfits"] == []


def test_people_list_only_their_own_items_and_only_reviewers_review(client, signup, market_open):
    owner, other = signup("owner@example.com"), signup("other@example.com")
    item_id = add_item(client, owner)
    assert client.post("/listings", json=listing_body(item_id), headers=other).status_code == 404
    listing = list_item(client, owner, item_id)
    assert client.get("/admin/reviews", headers=other).status_code == 403
    assert client.post(f"/admin/reviews/{listing['id']}", json={"result": "approve"}, headers=other).status_code == 403
    assert client.post(f"/listings/{listing['id']}/withdraw", headers=other).status_code == 404


def test_a_listing_needs_a_price_a_title_and_a_known_condition(client, signup, market_open):
    seller = signup()
    item_id = add_item(client, seller)
    for fields in ({"price": "0"}, {"price": "-3"}, {"title": " "}, {"kind": "broken"}, {"currency": "dollars"},
                   {"price": "1.234"}):
        assert client.post("/listings", json=listing_body(item_id, **fields), headers=seller).status_code == 422, fields
    assert item_status(client, seller, item_id) == "available"


def test_search_by_text_type_colour_size_condition_and_price(client, signup, market_open):
    seller, buyer, reviewer = signup("seller@example.com"), signup("buyer@example.com"), signup(REVIEWER)
    rows = (("White jalabiya", "جلابية", "أبيض", {"price": "20", "size": "L", "kind": "used"}),
            ("Black abaya", "عباية", "أسود", {"price": "80", "size": "M", "kind": "new"}),
            ("Heritage toob", "توب", "أحمر", {"price": "150", "size": None, "kind": "heritage", "currency": "SDG"}))
    for name, category, colour, fields in rows:
        publish(client, seller, reviewer, list_item(client, seller, add_item(client, seller, name, category, colour),
                                                    title=name, **fields)["id"])

    def found(**params):
        answer = client.get("/listings", params=params, headers=buyer)
        assert answer.status_code == 200, answer.text
        return sorted(row["title"] for row in answer.json())

    assert found() == ["Black abaya", "Heritage toob", "White jalabiya"]
    assert found(q="ABAYA") == ["Black abaya"]
    assert found(q="%") == []
    assert found(type="toob") == ["Heritage toob"]
    assert found(colour="white") == ["White jalabiya"]
    assert found(size="m") == ["Black abaya"]
    assert found(kind="heritage") == ["Heritage toob"]
    assert found(currency="usd", price_min="21") == ["Black abaya"]
    assert found(currency="USD", price_max="20") == ["White jalabiya"]
    assert client.get("/listings", params={"price_min": "1"}, headers=buyer).status_code == 422
    page = client.get("/listings", params={"limit": 1, "offset": 1}, headers=buyer)
    assert page.headers["X-Total-Count"] == "3" and len(page.json()) == 1


def test_listings_go_with_the_item_and_the_account_and_are_exported(client, signup, market_open):
    seller, reviewer = signup("seller@example.com"), signup(REVIEWER)
    first, second = add_item(client, seller), add_item(client, seller, name="Abaya", category="عباية")
    publish(client, seller, reviewer, list_item(client, seller, first)["id"])
    list_item(client, seller, second)
    exported = client.get("/me/export", headers=seller).json()["listings"]
    assert sorted(row["review_status"] for row in exported) == ["auto_checked", "published"]
    assert exported[0]["price"] == "25.50"

    assert client.delete(f"/items/{first}", headers=seller).status_code == 204
    assert client.get("/listings", headers=reviewer).json() == []
    assert [row["item_id"] for row in client.get("/listings/mine", headers=seller).json()] == [second]
    with SessionLocal() as db:
        assert db.query(ListingReview).count() == 1  # the second listing's automatic check


def add_photo(client, headers, item_id, **extra):
    return client.post(f"/items/{item_id}/photos", files={"file": ("p.jpg", make_image(), "image/jpeg")},
                       headers={**headers, **extra})


def test_a_listed_item_takes_no_new_photo(client, signup, market_open):
    """Phase 4h: buyers see the item's photos, so one added after the review would be shown without
    a review (M3). Refused from the moment the item is listed until the listing ends."""
    seller, buyer, reviewer = signup("seller@example.com"), signup("buyer@example.com"), signup(REVIEWER)
    item_id = add_item(client, seller)
    key = str(uuid.uuid4())
    first = add_photo(client, seller, item_id, **{"Idempotency-Key": key})
    assert first.status_code == 201
    listing_id = list_item(client, seller, item_id)["id"]

    def refused():
        answer = add_photo(client, seller, item_id)
        assert answer.status_code == 409 and answer.json()["detail"]["code"] == "item_listed", answer.text

    refused()  # waiting for the reviewer
    assert client.post(f"/admin/reviews/{listing_id}", json={"result": "approve"}, headers=reviewer).status_code == 200
    refused()
    assert client.post(f"/listings/{listing_id}/confirm", headers=seller).status_code == 200
    refused()
    assert len(client.get(f"/listings/{listing_id}", headers=buyer).json()["photos"]) == 1
    # An upload made before the listing and sent again after a lost answer still gets its answer.
    again = add_photo(client, seller, item_id, **{"Idempotency-Key": key})
    assert again.status_code == 201 and again.json()["id"] == first.json()["id"]

    assert client.post(f"/listings/{listing_id}/withdraw", headers=seller).status_code == 200
    assert add_photo(client, seller, item_id).status_code == 201


def test_a_listed_item_can_still_lose_a_photo(client, signup, market_open):
    seller = signup("seller@example.com")
    item_id = add_item(client, seller)
    photo_id = add_photo(client, seller, item_id).json()["id"]
    list_item(client, seller, item_id)
    assert client.delete(f"/items/{item_id}/photos/{photo_id}", headers=seller).status_code == 204
