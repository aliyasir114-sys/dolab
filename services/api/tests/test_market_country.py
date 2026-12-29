"""The market works in the country each person is in (phase 4e; notice #173; Ali, 2026-12-15).
A person chooses their country once; search shows them only listings in it, their listings are in
it, and only people there may write about or order a listing."""
from tests.test_conversations import published, start
from tests.test_market import REVIEWER, add_item, listing_body, market_open, signup  # noqa: F401


def test_the_country_is_a_setting_chosen_once_and_changed_later(client, signup):
    headers = signup(country=None)
    assert client.get("/me", headers=headers).json()["country"] is None
    assert client.get("/market", headers=headers).json()["country"] is None
    assert client.patch("/me", json={"country": " ss "}, headers=headers).json()["country"] == "SS"
    for wrong in ("SSD", "S", "1A", ""):
        assert client.patch("/me", json={"country": wrong}, headers=headers).status_code == 422, wrong
    # Sent empty, it is left as it was: a country can be changed, not taken away.
    assert client.patch("/me", json={"country": None}, headers=headers).json()["country"] == "SS"
    settings = client.get("/me/settings", headers=headers).json()
    assert settings["country"] == "SS"
    moved = client.patch("/me/settings", json={"country": "SD", "base_version": settings["version"]}, headers=headers)
    assert moved.status_code == 200 and moved.json()["country"] == "SD"
    assert client.get("/market", headers=headers).json()["country"] == "SD"


def test_the_market_asks_for_a_country_first(client, signup, market_open):  # noqa: F811
    headers = signup(country=None)
    item_id = add_item(client, headers)
    for answer in (client.get("/listings", headers=headers),
                   client.post("/listings", json=listing_body(item_id), headers=headers)):
        assert answer.status_code == 409
        assert answer.json()["detail"]["code"] == "country_needed"
    assert client.get(f"/items/{item_id}", headers=headers).json()["status"] == "available"


def test_people_see_write_about_and_order_only_listings_in_their_own_country(client, signup, market_open):  # noqa: F811
    seller, reviewer = signup("seller@example.com"), signup(REVIEWER)
    near, far = signup("near@example.com"), signup("far@example.com", country="SD")
    listing_id, _ = published(client, seller, reviewer)
    assert client.get(f"/listings/{listing_id}", headers=seller).json()["country"] == "SS"

    assert [l["id"] for l in client.get("/listings", headers=near).json()] == [listing_id]
    found = client.get("/listings", headers=far)
    assert found.json() == [] and found.headers["X-Total-Count"] == "0"
    far_detail = client.get(f"/listings/{listing_id}", headers=far)
    assert far_detail.status_code == 409
    assert far_detail.json()["detail"]["code"] == "other_country"
    for answer in (client.post("/conversations", json={"listing_id": listing_id, "body": "Still there?"}, headers=far),
                   client.post(f"/listings/{listing_id}/report", json={"reason": "fraud"}, headers=far),
                   client.post("/orders", json={"listing_id": listing_id}, headers=far)):
        assert answer.status_code == 409
        assert answer.json()["detail"]["code"] == "other_country"
    conversation = start(client, near, listing_id)
    assert client.post("/orders", json={"listing_id": listing_id}, headers=near).status_code == 201

    # Moving to another country ends a conversation's ability to write, even if it was started
    # before the move.
    assert client.patch("/me", json={"country": "SD"}, headers=near).status_code == 200
    moved = client.post(f"/conversations/{conversation['id']}/messages",
                        json={"body": "After moving"}, headers=near)
    assert moved.status_code == 409
    assert moved.json()["detail"]["code"] == "other_country"
    assert client.patch("/me", json={"country": "SS"}, headers=near).status_code == 200

    # The listing stays in the country it was made in when its seller moves.
    assert client.patch("/me", json={"country": "SD"}, headers=seller).status_code == 200
    assert [l["id"] for l in client.get("/listings", headers=near).json()] == [listing_id]
    assert client.get("/listings", headers=far).json() == []
