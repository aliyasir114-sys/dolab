"""The "Heritage Renewed" designers' corner (PRD H3, M1; phase 7, notice #219): an admin makes
accounts designers, a designer publishes designs from their own wardrobe items, a reviewer
approves or rejects them, and everyone signed in sees the published ones, with nothing about the
designer. The corner does not need the market to be open."""
import dataclasses

import pytest

from app import config
from app.db import SessionLocal
from app.models import Design
from tests.test_market import add_item, add_photo

ADMIN = "admin@example.com"
REVIEWER = "reviewer@example.com"
DESIGNER = "designer@example.com"


@pytest.fixture
def staff(monkeypatch):
    """An admin and a market reviewer; the market itself stays closed."""
    monkeypatch.setattr(config, "settings", dataclasses.replace(
        config.settings, admins=(ADMIN,), market_reviewers=(REVIEWER,), market_open=False))


def account_id(client, headers):
    return client.get("/me", headers=headers).json()["id"]


def set_type(client, admin, user_id, account_type):
    return client.put(f"/admin/users/{user_id}/account-type", json={"account_type": account_type}, headers=admin)


@pytest.fixture
def people(client, signup, staff):
    """An admin, a reviewer and a designer made one by the admin."""
    admin, reviewer, designer = signup(ADMIN), signup(REVIEWER), signup(DESIGNER)
    assert set_type(client, admin, account_id(client, designer), "designer").status_code == 200
    return admin, reviewer, designer


def design_body(item_id, **fields):
    return {"item_id": item_id, "title": "A jalabiya for the city", "description": "Cut short, in linen.",
            "country": "SD", "dress_key": "jalabiya", **fields}


def create(client, headers, item_id, **fields):
    answer = client.post("/designs", json=design_body(item_id, **fields), headers=headers)
    assert answer.status_code == 201, answer.text
    return answer.json()


def review(client, headers, design_id, result="approve", reason=None):
    body = {"result": result} if reason is None else {"result": result, "reason": reason}
    return client.post(f"/admin/designs/{design_id}", json=body, headers=headers)


def test_an_admin_makes_an_account_a_designer_and_back(client, signup, staff):
    admin, someone = signup(ADMIN), signup("someone@example.com")
    someone_id = account_id(client, someone)
    assert client.get("/designs/status", headers=someone).json() == {"designer": False, "reviewer": False}

    answer = set_type(client, admin, someone_id, "designer")
    assert answer.status_code == 200, answer.text
    assert answer.json()["account_type"] == "designer" and answer.json()["id"] == someone_id
    assert client.get("/me", headers=someone).json()["account_type"] == "designer"
    assert client.get("/designs/status", headers=someone).json() == {"designer": True, "reviewer": False}
    listed = {row["id"]: row for row in client.get("/admin/users", headers=admin).json()}
    assert listed[someone_id]["account_type"] == "designer"

    assert set_type(client, admin, someone_id, "individual").json()["account_type"] == "individual"
    assert client.get("/me", headers=someone).json()["account_type"] == "individual"
    # Only these two types are set from here; the store type is not.
    assert set_type(client, admin, someone_id, "store").status_code == 422


def test_only_admins_set_account_types(client, signup, staff):
    admin, reviewer, someone = signup(ADMIN), signup(REVIEWER), signup("someone@example.com")
    someone_id = account_id(client, someone)
    assert set_type(client, someone, someone_id, "designer").status_code == 403
    assert set_type(client, reviewer, someone_id, "designer").status_code == 403
    assert client.put(f"/admin/users/{someone_id}/account-type", json={"account_type": "designer"}).status_code == 401
    assert set_type(client, admin, "00000000-0000-4000-8000-000000000000", "designer").status_code == 404
    assert client.get("/me", headers=someone).json()["account_type"] == "individual"


def test_only_designers_publish_and_only_from_their_own_items(client, signup, people):
    _, _, designer = people
    someone = signup("someone@example.com")
    theirs = add_item(client, someone)
    refused = client.post("/designs", json=design_body(theirs), headers=someone)
    assert refused.status_code == 403 and refused.json()["detail"]["code"] == "designer_only"
    # Another person's item is not found, whoever owns it.
    assert client.post("/designs", json=design_body(theirs), headers=designer).status_code == 404

    item_id = add_item(client, designer)
    design = create(client, designer, item_id)
    assert design["review_status"] == "waiting" and design["mine"] is True and design["item_id"] == item_id
    assert design["published_at"] is None
    # The item's status does not change.
    assert client.get(f"/items/{item_id}", headers=designer).json()["status"] == "available"


def test_the_country_and_dress_come_from_the_heritage_content(client, people):
    _, _, designer = people
    item_id = add_item(client, designer)

    def refused(code, **fields):
        answer = client.post("/designs", json=design_body(item_id, **fields), headers=designer)
        assert answer.status_code == 422, answer.text
        if code:
            assert answer.json()["detail"]["code"] == code

    refused("unknown_country", country="AQ", dress_key=None)  # Antarctica: no heritage entries
    refused(None, country="Sudan")  # not a code at all
    refused("unknown_dress", dress_key="caftan")  # Morocco's, not Sudan's
    refused(None, title="  ")
    refused(None, title="x" * 81)
    refused(None, description="x" * 1001)

    lower = create(client, designer, item_id, country="ma", dress_key="caftan", description="  ")
    assert lower["country"] == "MA" and lower["dress_key"] == "caftan" and lower["description"] is None
    other = add_item(client, designer, name="Toob")
    assert create(client, designer, other, dress_key=None)["dress_key"] is None


def test_one_waiting_or_published_design_per_item(client, people):
    _, reviewer, designer = people
    item_id = add_item(client, designer)
    first = create(client, designer, item_id)
    again = client.post("/designs", json=design_body(item_id), headers=designer)
    assert again.status_code == 409 and again.json()["detail"]["code"] == "item_has_design"
    assert review(client, reviewer, first["id"]).status_code == 200
    assert client.post("/designs", json=design_body(item_id), headers=designer).status_code == 409

    # A rejected design frees its item.
    other = add_item(client, designer, name="Toob")
    rejected = create(client, designer, other)
    assert review(client, reviewer, rejected["id"], "reject", "The photos show another dress").status_code == 200
    create(client, designer, other)


def test_reviewers_and_admins_approve_or_reject_and_nobody_else(client, signup, people):
    admin, reviewer, designer = people
    someone = signup("someone@example.com")
    first = create(client, designer, add_item(client, designer))
    second = create(client, designer, add_item(client, designer, name="Toob"))

    for path in ("/admin/designs",):
        assert client.get(path, headers=someone).status_code == 403
        assert client.get(path, headers=designer).status_code == 403
    assert review(client, someone, first["id"]).status_code == 403
    assert review(client, designer, first["id"]).status_code == 403
    assert client.get(f"/designs/{first['id']}", headers=someone).status_code == 404

    waiting = client.get("/admin/designs", headers=reviewer).json()
    assert [row["id"] for row in waiting] == [first["id"], second["id"]]  # oldest first
    assert waiting[0]["review_status"] == "waiting" and waiting[0]["item_id"] == first["item_id"]
    assert [row["id"] for row in client.get("/admin/designs", headers=admin).json()] == [first["id"], second["id"]]
    assert client.get(f"/designs/{first['id']}", headers=reviewer).json()["review_status"] == "waiting"
    assert client.get("/designs/status", headers=reviewer).json() == {"designer": False, "reviewer": True}
    assert client.get("/designs/status", headers=admin).json() == {"designer": False, "reviewer": True}

    assert review(client, reviewer, first["id"], "reject").status_code == 422  # a rejection needs a reason
    approved = review(client, reviewer, first["id"])
    assert approved.status_code == 200 and approved.json()["review_status"] == "published"
    assert approved.json()["published_at"] is not None
    rejected = review(client, admin, second["id"], "reject", "  Not inspired by Sudan's dress  ")
    assert rejected.json()["review_status"] == "rejected"
    assert rejected.json()["reject_reason"] == "Not inspired by Sudan's dress"
    assert review(client, admin, second["id"]).status_code == 409
    assert review(client, reviewer, first["id"], "reject", "Too late").status_code == 409
    assert review(client, reviewer, "00000000-0000-4000-8000-000000000000").status_code == 404
    assert client.get("/admin/designs", headers=reviewer).json() == []
    with SessionLocal() as db:
        assert db.get(Design, first["id"]).reviewer_id == account_id(client, reviewer)

    mine = {row["id"]: row for row in client.get("/designs/mine", headers=designer).json()}
    assert mine[second["id"]]["reject_reason"] == "Not inspired by Sudan's dress"
    assert mine[first["id"]]["review_status"] == "published"
    assert client.get(f"/designs/{second['id']}", headers=someone).status_code == 404
    assert client.get(f"/designs/{second['id']}", headers=designer).json()["review_status"] == "rejected"


def test_everyone_sees_published_designs_by_country_without_the_designer(client, signup, people):
    _, reviewer, designer = people
    someone = signup("someone@example.com")
    item_id = add_item(client, designer)
    assert add_photo(client, designer, item_id).status_code == 201
    sudan = create(client, designer, item_id)
    morocco = create(client, designer, add_item(client, designer, name="Caftan"), country="MA", dress_key="caftan")
    waiting = create(client, designer, add_item(client, designer, name="Toob"))
    assert review(client, reviewer, sudan["id"]).status_code == 200
    assert review(client, reviewer, morocco["id"]).status_code == 200

    answer = client.get("/designs", headers=someone)
    assert answer.headers["X-Total-Count"] == "2"
    assert [row["id"] for row in answer.json()] == [morocco["id"], sudan["id"]]  # newest first
    shown = answer.json()[1]
    assert shown["mine"] is False and shown["title"] == "A jalabiya for the city"
    assert shown["review_status"] is None and shown["item_id"] is None and shown["reject_reason"] is None
    assert len(shown["photos"]) == 1 and shown["photos"][0]["url"].startswith("/v1/")
    # Nothing about the designer: no email address, no account id.
    assert DESIGNER not in answer.text and account_id(client, designer) not in answer.text
    assert waiting["id"] not in answer.text

    by_country = client.get("/designs", params={"country": "ma"}, headers=someone)
    assert by_country.headers["X-Total-Count"] == "1" and [r["id"] for r in by_country.json()] == [morocco["id"]]
    assert client.get("/designs", params={"country": "FR"}, headers=someone).json() == []
    paged = client.get("/designs", params={"offset": 1, "limit": 1}, headers=someone)
    assert paged.headers["X-Total-Count"] == "2" and [r["id"] for r in paged.json()] == [sudan["id"]]
    assert client.get("/designs", params={"limit": 51}, headers=someone).status_code == 422
    assert client.get("/designs").status_code == 401

    one = client.get(f"/designs/{sudan['id']}", headers=someone)
    assert one.status_code == 200 and DESIGNER not in one.text
    assert client.get(f"/designs/{waiting['id']}", headers=someone).status_code == 404
    assert client.get(f"/designs/{sudan['id']}", headers=designer).json()["mine"] is True


def test_an_item_in_a_design_takes_no_new_photo(client, people):
    """Like a listed item (phase 4h): others see the item's photos, so one added after the review
    would be shown without one."""
    _, reviewer, designer = people
    item_id = add_item(client, designer)
    design = create(client, designer, item_id)
    refused = add_photo(client, designer, item_id)
    assert refused.status_code == 409 and refused.json()["detail"]["code"] == "item_in_design"
    assert review(client, reviewer, design["id"], "reject", "Blurry").status_code == 200
    assert add_photo(client, designer, item_id).status_code == 201


def test_the_designer_withdraws_their_own_design(client, signup, people):
    _, reviewer, designer = people
    someone = signup("someone@example.com")
    item_id = add_item(client, designer)
    assert add_photo(client, designer, item_id).status_code == 201
    design = create(client, designer, item_id)
    assert review(client, reviewer, design["id"]).status_code == 200

    assert client.delete(f"/designs/{design['id']}", headers=someone).status_code == 404
    assert client.delete(f"/designs/{design['id']}", headers=reviewer).status_code == 404
    assert client.delete(f"/designs/{design['id']}", headers=designer).status_code == 204
    assert client.delete(f"/designs/{design['id']}", headers=designer).status_code == 404
    assert client.get("/designs", headers=someone).json() == []
    assert client.get("/designs/mine", headers=designer).json() == []
    # The item and its photo stay, and it may back a new design.
    assert len(client.get(f"/items/{item_id}/photos", headers=designer).json()) == 1
    create(client, designer, item_id)


def test_an_account_no_longer_a_designer_keeps_its_designs_but_makes_no_new_one(client, people):
    admin, reviewer, designer = people
    design = create(client, designer, add_item(client, designer))
    assert set_type(client, admin, account_id(client, designer), "individual").status_code == 200
    assert client.post("/designs", json=design_body(add_item(client, designer, name="Toob")),
                       headers=designer).status_code == 403
    assert [row["id"] for row in client.get("/designs/mine", headers=designer).json()] == [design["id"]]
    assert client.delete(f"/designs/{design['id']}", headers=designer).status_code == 204


def test_designs_go_with_the_item_and_the_account_and_are_exported(client, signup, people):
    _, reviewer, designer = people
    someone = signup("someone@example.com")
    first, second = add_item(client, designer), add_item(client, designer, name="Toob")
    gone_with_item = create(client, designer, first)
    kept = create(client, designer, second, description=None)
    assert review(client, reviewer, gone_with_item["id"]).status_code == 200
    assert review(client, reviewer, kept["id"], "reject", "Blurry").status_code == 200

    exported = client.get("/me/export", headers=designer).json()["designs"]
    assert [row["id"] for row in exported] == [gone_with_item["id"], kept["id"]]
    assert exported[1]["reject_reason"] == "Blurry" and exported[1]["country"] == "SD"
    assert "reviewer_id" not in exported[0]
    assert client.get("/me/export", headers=someone).json()["designs"] == []

    assert client.delete(f"/items/{first}", headers=designer).status_code == 204
    assert client.get("/designs", headers=someone).json() == []
    assert [row["id"] for row in client.get("/designs/mine", headers=designer).json()] == [kept["id"]]

    # The reviewer's account going leaves the design with no reviewer.
    assert client.delete("/me", headers=reviewer).status_code == 204
    with SessionLocal() as db:
        assert db.get(Design, kept["id"]).reviewer_id is None

    assert client.delete("/me", headers=designer).status_code == 204
    with SessionLocal() as db:
        assert db.query(Design).count() == 0


def test_the_corner_works_while_the_market_is_closed(client, people):
    _, reviewer, designer = people
    assert client.get("/listings", headers=designer).status_code == 404  # the market is closed
    design = create(client, designer, add_item(client, designer))
    assert review(client, reviewer, design["id"]).status_code == 200
    assert len(client.get("/designs", headers=designer).json()) == 1
