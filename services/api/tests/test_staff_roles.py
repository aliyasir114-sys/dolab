"""The DOLAB team (notice #206): an admin gives an existing account a role from the admin panel,
and takes it back. Admins stay in DOLAB_ADMINS only."""
from tests.test_admin import ADMIN, admins  # noqa: F401
from tests.test_conversations import published
from tests.test_market import REVIEWER, add_item, list_item, market_open, signup  # noqa: F401


def me_id(client, headers):
    return client.get("/me", headers=headers).json()["id"]


def test_only_an_admin_manages_the_team(client, signup, admins):  # noqa: F811
    admin, someone = signup(ADMIN), signup("someone@example.com")
    body = {"email": "someone@example.com", "role": "market_reviewer"}
    assert client.get("/admin/staff", headers=someone).status_code == 403
    assert client.post("/admin/staff", json=body, headers=someone).status_code == 403
    assert client.delete(f"/admin/staff/{me_id(client, someone)}/market_reviewer", headers=someone).status_code == 403
    assert client.post("/admin/staff", json=body).status_code == 401
    assert client.post("/admin/staff", json=body, headers=admin).status_code == 201


def test_no_role_makes_an_admin(client, signup, admins):  # noqa: F811
    admin = signup(ADMIN)
    signup("someone@example.com")
    for role in ("admin", "owner", ""):
        answer = client.post("/admin/staff", json={"email": "someone@example.com", "role": role}, headers=admin)
        assert answer.status_code == 422, role


def test_add_list_and_remove(client, signup, admins):  # noqa: F811
    admin = signup(ADMIN)
    member = signup("Member@Example.com")
    assert client.post("/admin/staff", json={"email": "nobody@example.com", "role": "reports_follower"},
                       headers=admin).json()["detail"]["code"] == "no_account"
    added = client.post("/admin/staff", json={"email": " member@EXAMPLE.com ", "role": "reports_follower"}, headers=admin)
    assert added.status_code == 201
    assert added.json()["source"] == "panel" and added.json()["granted_by"] == ADMIN
    again = client.post("/admin/staff", json={"email": "member@example.com", "role": "reports_follower"}, headers=admin)
    assert again.status_code == 409 and again.json()["detail"]["code"] == "already_has_role"
    assert client.post("/admin/staff", json={"email": "member@example.com", "role": "heritage_reviewer"},
                       headers=admin).status_code == 201

    team = client.get("/admin/staff", headers=admin).json()
    panel = [(m["email"], m["role"]) for m in team if m["source"] == "panel"]
    assert panel == [("member@example.com", "heritage_reviewer"), ("member@example.com", "reports_follower")]
    # The admin from the server's settings is listed too, and cannot be removed from here.
    assert {"email": ADMIN, "role": "admin", "source": "config"}.items() <= next(
        m for m in team if m["source"] == "config").items()
    assert client.delete(f"/admin/staff/{me_id(client, admin)}/market_reviewer", headers=admin).status_code == 404

    user_id = me_id(client, member)
    assert client.delete(f"/admin/staff/{user_id}/reports_follower", headers=admin).status_code == 204
    assert client.delete(f"/admin/staff/{user_id}/reports_follower", headers=admin).status_code == 404
    assert [m["role"] for m in client.get("/admin/staff", headers=admin).json() if m["source"] == "panel"] == [
        "heritage_reviewer"]


def test_a_market_reviewer_from_the_panel_reviews_and_decides_reports(client, signup, admins, market_open):  # noqa: F811
    admin, seller = signup(ADMIN), signup("seller@example.com")
    member = signup("member@example.com")
    waiting = list_item(client, seller, add_item(client, seller, name="Abaya", category="عباية"))
    assert client.get("/market", headers=member).json()["reviewer"] is False
    assert client.get("/admin/reviews", headers=member).status_code == 403

    client.post("/admin/staff", json={"email": "member@example.com", "role": "market_reviewer"}, headers=admin)
    status = client.get("/market", headers=member).json()
    assert status["reviewer"] is True and status["reports"] is True
    assert [l["id"] for l in client.get("/admin/reviews", headers=member).json()] == [waiting["id"]]
    assert client.post(f"/admin/reviews/{waiting['id']}", json={"result": "approve"}, headers=member).status_code == 200
    assert client.get("/admin/reports", headers=member).status_code == 200
    # The admin panel itself stays closed to them.
    assert client.get("/admin/overview", headers=member).status_code == 403

    client.delete(f"/admin/staff/{me_id(client, member)}/market_reviewer", headers=admin)
    assert client.get("/admin/reviews", headers=member).status_code == 403


def test_a_report_follower_decides_reports_but_does_not_review(client, signup, admins, market_open):  # noqa: F811
    admin, seller, reviewer = signup(ADMIN), signup("seller@example.com"), signup(REVIEWER)
    follower, buyer = signup("follower@example.com"), signup("buyer@example.com")
    listing_id, _ = published(client, seller, reviewer)
    report = client.post(f"/listings/{listing_id}/report", json={"reason": "fraud"}, headers=buyer).json()
    client.post("/admin/staff", json={"email": "follower@example.com", "role": "reports_follower"}, headers=admin)

    status = client.get("/market", headers=follower).json()
    assert status["reviewer"] is False and status["reports"] is True
    assert client.get("/admin/reviews", headers=follower).status_code == 403
    assert [r["id"] for r in client.get("/admin/reports", headers=follower).json()] == [report["id"]]
    assert client.post(f"/admin/reports/{report['id']}", json={"result": "dismiss"}, headers=follower).status_code == 200


def test_the_role_goes_with_the_account_and_is_in_its_export(client, signup, admins):  # noqa: F811
    admin = signup(ADMIN)
    member = signup("member@example.com")
    client.post("/admin/staff", json={"email": "member@example.com", "role": "heritage_reviewer"}, headers=admin)
    exported = client.get("/me/export", headers=member).json()
    assert [r["role"] for r in exported["team_roles"]] == ["heritage_reviewer"]
    assert client.request("DELETE", "/me", json={"password": "a-long-test-password"}, headers=member).status_code in (200, 204)
    assert [m for m in client.get("/admin/staff", headers=admin).json() if m["source"] == "panel"] == []
