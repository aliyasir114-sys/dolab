"""The stylist (PRD 4.3; phase 3): today's outfits, wearing one, turning one down."""
from datetime import date, datetime, timedelta, timezone

import pytest

from app import clock, stylist
from app.db import SessionLocal
from app.item_types import type_of
from app.models import Item
from tests.items import patch_item

TODAY = date(2026, 12, 15)


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    monkeypatch.setattr(clock, "now", lambda: datetime(2026, 12, 15, 9, 0, tzinfo=timezone.utc))


def add(client, headers, name, category, colour=None, *, added_days_ago=1, status="available"):
    body = {"name": name, "category": category}
    if colour:
        body["primary_color"] = colour
    item = client.post("/items", json=body, headers=headers)
    assert item.status_code == 201, item.text
    item = item.json()
    with SessionLocal() as db:
        row = db.get(Item, item["id"])
        row.added_at = datetime(2026, 12, 15, 8, 0, tzinfo=timezone.utc) - timedelta(days=added_days_ago)
        db.commit()
    if status != "available":
        assert patch_item(client, item["id"], {"status": status}, headers).status_code == 200
    return item["id"]


def today(client, headers, occasion="daily"):
    answer = client.get("/outfits/today", params={"occasion": occasion}, headers=headers)
    assert answer.status_code == 200, answer.text
    return answer.json()


def names(outfit):
    return sorted(item["name"] for item in outfit["items"])


def test_types_and_colours_are_read_in_either_language():
    assert type_of("جلابية").key == "jalabiya" and type_of(" Jalabiya ").key == "jalabiya"
    assert type_of("عمة").key == type_of("عِمّة").key == "imma"
    assert type_of("kilt") is None
    assert stylist.colour_key("كحلي") == stylist.colour_key("Navy") == stylist.colour_key("navy") == "navy"
    assert stylist.colour_key("Teal") is None
    assert stylist.signature(["b", "a"]) == stylist.signature(["a", "b"])


def test_three_outfits_from_available_items_with_shoes_and_reasons(client, signup):
    headers = signup()
    for name, colour in (("White jalabiya", "أبيض"), ("Grey jalabiya", "رمادي"), ("Blue jalabiya", "أزرق")):
        add(client, headers, name, "جلابية", colour)
    add(client, headers, "Brown shoes", "حذاء", "بني")
    add(client, headers, "Imma", "عمة", "أبيض")
    add(client, headers, "Laundry jalabiya", "جلابية", "أبيض", status="laundry")
    found = today(client, headers)
    assert found["day"] == "2026-12-15" and found["occasion"] == "daily" and found["left_out"] == 0
    outfits = found["outfits"]
    assert len(outfits) == 3
    for outfit in outfits:
        assert outfit["complete"] and outfit["missing"] == []
        assert "Brown shoes" in names(outfit) and "Imma" in names(outfit)
        assert "Laundry jalabiya" not in names(outfit)
        assert {"code": "occasion", "occasion": "daily", "colour": None, "item_id": None, "days": None} in outfit["reasons"]
        assert len(outfit["id"]) == 64
    blue = next(o for o in outfits if "Blue jalabiya" in names(o))
    assert any(r["code"] == "one_colour" and r["colour"] == "blue" for r in blue["reasons"])
    # The same answer all day.
    assert today(client, headers) == found


def test_tops_and_bottoms_pair_without_clashing_colours(client, signup):
    headers = signup()
    add(client, headers, "Red shirt", "Shirt", "Red")
    add(client, headers, "Green trousers", "Trousers", "Green")
    add(client, headers, "Black trousers", "Trousers", "Black")
    add(client, headers, "Shoes", "Shoes", "Black")
    outfits = today(client, headers)["outfits"]
    assert [names(o) for o in outfits] == [["Black trousers", "Red shirt", "Shoes"]]


def test_occasions_choose_the_types(client, signup):
    headers = signup()
    add(client, headers, "T-shirt", "تيشيرت", "أبيض")
    add(client, headers, "Jeans", "جينز", "كحلي")
    add(client, headers, "Sandals", "صندل", "بني")
    assert len(today(client, headers, "daily")["outfits"]) == 1
    assert today(client, headers, "work")["outfits"] == []
    assert client.get("/outfits/today", params={"occasion": "party"}, headers=headers).status_code == 422


def test_an_outfit_that_lacks_a_piece_says_which(client, signup):
    headers = signup()
    add(client, headers, "Toob", "توب", "أحمر")
    add(client, headers, "Shirt", "قميص", "أبيض")
    add(client, headers, "My kilt", "kilt", "أسود")
    found = today(client, headers)
    assert found["left_out"] == 1
    missing = {names(o)[0]: o["missing"] for o in found["outfits"]}
    assert missing == {"Toob": ["feet"], "Shirt": ["bottom", "feet"]}
    assert all(not o["complete"] for o in found["outfits"])


def test_a_head_piece_only_with_what_it_is_worn_with(client, signup):
    headers = signup()
    add(client, headers, "Toob", "توب", "أبيض")
    add(client, headers, "Cap", "طاقية", "أبيض")
    add(client, headers, "Shoes", "حذاء", "أسود")
    assert names(today(client, headers)["outfits"][0]) == ["Shoes", "Toob"]


def test_pieces_not_worn_lately_come_first_and_say_so(client, signup):
    headers = signup()
    old = add(client, headers, "Old jalabiya", "جلابية", "أبيض", added_days_ago=90)
    for i in range(3):
        add(client, headers, f"New jalabiya {i}", "جلابية", "أبيض")
    add(client, headers, "Shoes", "حذاء", "أسود")
    first = today(client, headers)["outfits"][0]
    assert "Old jalabiya" in names(first)
    assert {"code": "not_worn_lately", "item_id": old, "days": 90, "occasion": None, "colour": None} in first["reasons"]


def test_wearing_an_outfit_records_every_item_once_and_it_is_not_suggested_again(client, signup):
    headers = signup()
    a = add(client, headers, "Jalabiya A", "جلابية", "أبيض")
    add(client, headers, "Jalabiya B", "جلابية", "أبيض")
    shoes = add(client, headers, "Shoes", "حذاء", "أسود")
    outfit = next(o for o in today(client, headers)["outfits"] if "Jalabiya A" in names(o))
    ids = [item["id"] for item in outfit["items"]]
    worn = client.post("/outfits/wear", json={"item_ids": ids}, headers=headers)
    assert worn.status_code == 200, worn.text
    assert {i["id"]: (i["wear_count"], i["last_worn_at"]) for i in worn.json()} == {
        a: (1, "2026-12-15"), shoes: (1, "2026-12-15")}
    again = client.post("/outfits/wear", json={"item_ids": ids}, headers=headers)
    assert [i["wear_count"] for i in again.json()] == [1, 1]
    assert all("Jalabiya A" not in names(o) for o in today(client, headers)["outfits"])
    # The single-item wear agrees: already recorded today.
    assert client.post(f"/items/{a}/wear", headers=headers).json()["wear_count"] == 1


def test_only_own_available_items_can_be_worn(client, signup):
    headers = signup()
    other = signup("other@example.com")
    mine = add(client, headers, "Mine", "جلابية")
    theirs = add(client, other, "Theirs", "جلابية")
    washing = add(client, headers, "Washing", "جلابية", status="laundry")
    assert client.post("/outfits/wear", json={"item_ids": [mine, theirs]}, headers=headers).status_code == 404
    assert client.post("/outfits/wear", json={"item_ids": [mine, washing]}, headers=headers).status_code == 409
    assert client.get(f"/items/{mine}", headers=headers).json()["wear_count"] == 0
    assert client.post("/outfits/wear", json={"item_ids": []}, headers=headers).status_code == 422


def test_an_outfit_turned_down_comes_back_after_30_days(client, signup, monkeypatch):
    headers = signup()
    add(client, headers, "Jalabiya", "جلابية", "أبيض")
    outfit = today(client, headers)["outfits"][0]
    gone = client.post("/outfits/dismiss", json={"outfit_id": outfit["id"]}, headers=headers)
    assert gone.status_code == 204
    assert today(client, headers)["outfits"] == []
    assert [d["outfit_id"] for d in client.get("/me/export", headers=headers).json()["outfit_dismissals"]] == [
        outfit["id"]]
    assert client.post("/outfits/dismiss", json={"outfit_id": "not-an-id"}, headers=headers).status_code == 422
    # Another person's turn-down is theirs alone.
    other = signup("other@example.com")
    assert client.post("/outfits/dismiss", json={"outfit_id": outfit["id"]}, headers=other).status_code == 204
    monkeypatch.setattr(clock, "now", lambda: datetime(2027, 1, 14, 9, 0, tzinfo=timezone.utc))
    assert [o["id"] for o in today(client, headers)["outfits"]] == [outfit["id"]]


def test_the_stylist_needs_a_session(client):
    assert client.get("/outfits/today").status_code == 401
