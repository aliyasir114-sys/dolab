"""Finding items in the wardrobe (PRD W9): by words in the name or type, by type and by colour, with
the status and unworn filters, over the whole wardrobe and not one page of it."""
import pytest


@pytest.fixture
def wardrobe(client, signup):
    headers = signup()
    for name, category, colour in (
        ("Friday jalabiya", "جلابية", "أبيض"),
        ("قميص العمل", "Shirt", "white"),
        ("Blue one", "قميص", "كحلي"),
        ("Turban", "عِمّة", "White"),
        ("100% cotton", "قفطان", None),
    ):
        body = {"name": name, "category": category, "primary_color": colour}
        assert client.post("/items", json=body, headers=headers).status_code == 201
    return headers


def names(client, headers, **params):
    answer = client.get("/items", params=params, headers=headers)
    assert answer.status_code == 200, answer.text
    found = [item["name"] for item in answer.json()]
    if "limit" not in params:
        assert answer.headers["X-Total-Count"] == str(len(found))
    return found


def test_words_are_found_in_the_name_or_the_type(client, wardrobe):
    assert names(client, wardrobe, q="  FRIDAY ") == ["Friday jalabiya"]
    assert names(client, wardrobe, q="قميص") == ["قميص العمل", "Blue one"]  # one by name, one by type
    assert names(client, wardrobe, q="قفط") == ["100% cotton"]  # a type typed by hand
    assert names(client, wardrobe, q="عمة") == ["Turban"]  # without the vowel marks of عِمّة
    assert names(client, wardrobe, q="nothing like this") == []
    assert len(names(client, wardrobe, q="   ")) == 5


def test_the_words_are_not_a_pattern(client, wardrobe):
    assert names(client, wardrobe, q="%") == ["100% cotton"]
    assert names(client, wardrobe, q="_") == []


def test_a_type_or_colour_matches_its_name_in_either_language(client, wardrobe):
    assert names(client, wardrobe, type="shirt") == ["قميص العمل", "Blue one"]
    assert names(client, wardrobe, type="imma") == ["Turban"]
    assert names(client, wardrobe, colour="white") == ["Friday jalabiya", "قميص العمل", "Turban"]
    assert names(client, wardrobe, type="bag") == [] and names(client, wardrobe, colour="no-such") == []


def test_the_filters_work_together_and_across_pages(client, wardrobe):
    assert names(client, wardrobe, type="shirt", colour="white", q="العمل", status="available") == ["قميص العمل"]
    assert names(client, wardrobe, type="shirt", status="laundry") == []
    page = client.get("/items", params={"colour": "white", "limit": 1, "offset": 2}, headers=wardrobe)
    assert [item["name"] for item in page.json()] == ["Turban"] and page.headers["X-Total-Count"] == "3"
    assert names(client, wardrobe, unworn="true", q="friday") == []  # added today, so not unworn


def test_only_the_persons_own_items(client, wardrobe, signup):
    other = signup("other@example.com")
    assert names(client, other, q="friday") == [] and names(client, other, colour="white") == []
