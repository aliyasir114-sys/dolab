"""The admin panel (X1; phase 4f, notice #176): only the accounts in DOLAB_ADMINS see the counts
and the list of accounts, and an admin reviews the market too."""
import dataclasses

import pytest

from app import config
from tests.test_conversations import published
from tests.test_market import REVIEWER, add_item, list_item, market_open, signup  # noqa: F401

ADMIN = "admin@example.com"


@pytest.fixture
def admins(monkeypatch):
    monkeypatch.setattr(config, "settings", dataclasses.replace(config.settings, admins=(ADMIN,)))


def test_only_admins_see_the_panel(client, signup, admins):  # noqa: F811
    admin, someone = signup(ADMIN), signup("someone@example.com")
    assert client.get("/admin", headers=admin).json() == {"admin": True}
    assert client.get("/admin", headers=someone).json() == {"admin": False}
    for path in ("/admin/overview", "/admin/users"):
        assert client.get(path, headers=someone).status_code == 403, path
        assert client.get(path).status_code == 401, path
        assert client.get(path, headers=admin).status_code == 200, path


def test_nobody_is_an_admin_by_default(client, signup):  # noqa: F811
    headers = signup(ADMIN)
    assert client.get("/admin", headers=headers).json() == {"admin": False}
    assert client.get("/admin/overview", headers=headers).status_code == 403


def test_the_overview_counts_without_naming_anyone(client, signup, admins, market_open):  # noqa: F811
    admin, seller, reviewer = signup(ADMIN), signup("seller@example.com"), signup(REVIEWER)
    listing_id, _ = published(client, seller, reviewer)
    waiting = list_item(client, seller, add_item(client, seller, name="Abaya", category="عباية"))
    rejected = list_item(client, seller, add_item(client, seller, name="Shirt", category="قميص"))
    assert client.post(f"/admin/reviews/{rejected['id']}", json={"result": "reject", "reason": "Photo is blurry"},
                       headers=reviewer).status_code == 200
    buyer = signup("buyer@example.com")
    assert client.post(f"/listings/{listing_id}/report", json={"reason": "fraud"}, headers=buyer).status_code == 201
    assert client.post("/orders", json={"listing_id": listing_id}, headers=buyer).status_code == 201

    answer = client.get("/admin/overview", headers=admin).json()
    assert answer["market_open"] is True
    assert answer["users"] == 4 and answer["users_new_7_days"] == 4 and answer["users_new_30_days"] == 4
    assert answer["items"] == 3
    assert answer["listings"] == {"published": 1, "auto_checked": 1, "rejected": 1}
    assert answer["approved_today"] == 1 and answer["rejected_today"] == 1
    assert answer["open_reports"] == 1
    assert answer["orders"] == {"requested": 1}
    assert answer["donations"] == 0 and answer["donated_items"] == 0
    assert waiting["review_status"] == "auto_checked"
    assert "seller@example.com" not in str(answer)


def test_the_list_of_accounts_says_how_much_each_holds_not_what(client, signup, admins, market_open):  # noqa: F811
    admin, seller, reviewer = signup(ADMIN), signup("seller@example.com"), signup(REVIEWER)
    listing_id, item_id = published(client, seller, reviewer)
    signup("buyer@example.com", country=None)
    signup("buyer2@example.com")
    assert client.post(f"/listings/{listing_id}/report", json={"reason": "fraud"},
                       headers=signup("reporter@example.com")).status_code == 201

    answer = client.get("/admin/users", headers=admin)
    assert answer.headers["X-Total-Count"] == "6"
    rows = answer.json()
    assert [row["email"] for row in rows][:2] == ["reporter@example.com", "buyer2@example.com"]
    found = {row["email"]: row for row in rows}
    assert found["seller@example.com"]["items"] == 1
    assert found["seller@example.com"]["listings"] == 1
    assert found["seller@example.com"]["open_reports"] == 1
    assert found["seller@example.com"]["country"] == "SS"
    assert found["buyer@example.com"]["country"] is None
    assert set(rows[0]) == {"id", "email", "created_at", "country", "locale", "account_type", "items", "listings",
                            "open_reports"}
    assert item_id not in answer.text and listing_id not in answer.text

    narrowed = client.get("/admin/users", params={"q": " BUYER "}, headers=admin)
    assert narrowed.headers["X-Total-Count"] == "2"
    assert {row["email"] for row in narrowed.json()} == {"buyer@example.com", "buyer2@example.com"}
    # A % or _ in the search is the character itself, not a wildcard.
    assert client.get("/admin/users", params={"q": "%"}, headers=admin).json() == []
    paged = client.get("/admin/users", params={"limit": 2, "offset": 2}, headers=admin).json()
    assert [row["email"] for row in paged] == [row["email"] for row in rows[2:4]]
    assert client.get("/admin/users", params={"limit": 51}, headers=admin).status_code == 422


def test_an_admin_reviews_the_market_too(client, signup, monkeypatch):  # noqa: F811
    monkeypatch.setattr(config, "settings", dataclasses.replace(config.settings, market_open=True, admins=(ADMIN,)))
    seller, admin = signup("seller@example.com"), signup(ADMIN)
    assert client.get("/market", headers=admin).json()["reviewer"] is True
    listing = list_item(client, seller, add_item(client, seller))
    assert client.post(f"/admin/reviews/{listing['id']}", json={"result": "approve"}, headers=admin).status_code == 200
    assert client.get("/admin/reports", headers=admin).status_code == 200


def test_admins_are_read_from_the_environment(monkeypatch):
    monkeypatch.setenv("DOLAB_ADMINS", " Ali@Example.com, ali@example.com ,,b@example.com")
    assert config.load_settings().admins == ("ali@example.com", "b@example.com")
