"""Conversations between a buyer and a seller about a listing (M6; phase 4d,
docs/proposals/phase-4-market.md)."""
from datetime import timedelta

import pytest

from app import clock
from app.routers import conversations
from tests.test_market import REVIEWER, add_item, item_status, list_item, market_open, signup, publish  # noqa: F401


@pytest.fixture
def people(client, signup, market_open):  # noqa: F811
    seller, buyer, reviewer = signup("seller@example.com"), signup("buyer@example.com"), signup(REVIEWER)
    return seller, buyer, reviewer


def published(client, seller, reviewer, **fields):
    item_id = add_item(client, seller)
    listing = list_item(client, seller, item_id, **fields)
    publish(client, seller, reviewer, listing["id"])
    return listing["id"], item_id


def start(client, headers, listing_id, body="Is it still available?"):
    answer = client.post("/conversations", json={"listing_id": listing_id, "body": body}, headers=headers)
    assert answer.status_code == 201, answer.text
    return answer.json()


def send(client, headers, conversation_id, body):
    return client.post(f"/conversations/{conversation_id}/messages", json={"body": body}, headers=headers)


def test_conversations_are_closed_with_the_market(client, signup):
    headers = signup()
    assert client.get("/conversations", headers=headers).status_code == 404
    assert client.get("/conversations/unread", headers=headers).status_code == 404
    assert client.post("/conversations", json={"listing_id": "x", "body": "hi"}, headers=headers).status_code == 404


def test_a_buyer_and_the_seller_talk_without_seeing_who_the_other_is(client, people):
    seller, buyer, reviewer = people
    listing_id, _ = published(client, seller, reviewer)
    started = start(client, buyer, listing_id, "  Is it still available?  ")
    assert started["role"] == "buyer" and started["open"] and started["title"] == "White jalabiya, worn twice"
    assert started["listing_id"] == listing_id and started["message_count"] == 1 and started["unread"] == 0

    assert client.get("/conversations/unread", headers=seller).json() == {"unread": 1}
    [seen] = client.get("/conversations", headers=seller).json()
    assert seen["id"] == started["id"] and seen["role"] == "seller" and seen["unread"] == 1
    detail = client.get(f"/conversations/{started['id']}", headers=seller).json()
    assert [(m["n"], m["mine"], m["body"]) for m in detail["messages"]] == [(1, False, "Is it still available?")]
    # Reading the conversation marks nothing; the app says what was read.
    assert client.get("/conversations/unread", headers=seller).json() == {"unread": 1}
    read = client.post(f"/conversations/{started['id']}/read", json={"up_to": 1}, headers=seller).json()
    assert read["unread"] == 0
    assert client.get("/conversations/unread", headers=seller).json() == {"unread": 0}

    answer = send(client, seller, started["id"], "Yes, it is.")
    assert answer.status_code == 201 and answer.json()["n"] == 2 and answer.json()["mine"]
    detail = client.get(f"/conversations/{started['id']}", headers=buyer).json()
    assert detail["unread"] == 1
    assert [(m["mine"], m["body"]) for m in detail["messages"]] == [(True, "Is it still available?"),
                                                                     (False, "Yes, it is.")]
    # Nothing in any answer says who the other side is.
    text = str(detail) + str(client.get("/conversations", headers=buyer).json())
    assert "seller@example.com" not in text and "buyer@example.com" not in text and "seller_id" not in text


def test_a_second_message_from_the_listing_page_goes_to_the_same_conversation(client, people):
    seller, buyer, reviewer = people
    listing_id, _ = published(client, seller, reviewer)
    first = start(client, buyer, listing_id)
    again = start(client, buyer, listing_id, "Can you do 20?")
    assert again["id"] == first["id"] and again["message_count"] == 2
    found = client.get("/conversations", params={"listing_id": listing_id}, headers=buyer)
    assert [c["id"] for c in found.json()] == [first["id"]] and found.headers["X-Total-Count"] == "1"
    assert client.get("/conversations", params={"listing_id": "other"}, headers=buyer).json() == []


def test_only_the_two_sides_see_a_conversation(client, people, signup):
    seller, buyer, reviewer = people
    listing_id, _ = published(client, seller, reviewer)
    conversation = start(client, buyer, listing_id)
    other = signup("other@example.com")
    assert client.get(f"/conversations/{conversation['id']}", headers=other).status_code == 404
    assert send(client, other, conversation["id"], "hello").status_code == 404
    assert client.post(f"/conversations/{conversation['id']}/read", json={"up_to": 1}, headers=other).status_code == 404
    assert client.get("/conversations", headers=other).json() == []
    assert client.get(f"/conversations/{conversation['id']}", headers=reviewer).status_code == 404


def test_a_seller_answers_but_cannot_start_and_nobody_writes_about_an_unpublished_listing(client, people):
    seller, buyer, reviewer = people
    listing_id, _ = published(client, seller, reviewer)
    answer = client.post("/conversations", json={"listing_id": listing_id, "body": "hi"}, headers=seller)
    assert answer.status_code == 409
    waiting = list_item(client, seller, add_item(client, seller, name="Blue thobe", colour="أزرق"))
    assert client.post("/conversations", json={"listing_id": waiting["id"], "body": "hi"},
                       headers=buyer).status_code == 404
    assert client.post("/conversations", json={"listing_id": "missing", "body": "hi"},
                       headers=buyer).status_code == 404


def test_messages_are_text_of_one_to_a_thousand_characters(client, people):
    seller, buyer, reviewer = people
    listing_id, _ = published(client, seller, reviewer)
    conversation = start(client, buyer, listing_id)
    assert send(client, buyer, conversation["id"], "   ").status_code == 422
    assert send(client, buyer, conversation["id"], "x" * 1001).status_code == 422
    assert send(client, buyer, conversation["id"], "x" * 1000).status_code == 201
    assert client.post("/conversations", json={"listing_id": listing_id, "body": ""},
                       headers=buyer).status_code == 422


def test_once_the_listing_ends_the_conversation_can_only_be_read(client, people):
    seller, buyer, reviewer = people
    listing_id, item_id = published(client, seller, reviewer)
    conversation = start(client, buyer, listing_id)
    assert client.post(f"/listings/{listing_id}/withdraw", headers=seller).status_code == 200
    detail = client.get(f"/conversations/{conversation['id']}", headers=buyer).json()
    assert detail["open"] is False and len(detail["messages"]) == 1
    assert send(client, seller, conversation["id"], "Sorry, it's gone.").status_code == 409
    assert send(client, buyer, conversation["id"], "Oh well.").status_code == 409
    assert client.post("/conversations", json={"listing_id": listing_id, "body": "Still there?"},
                       headers=buyer).status_code == 404

    # When the item is deleted its listing goes too; the conversation stays, with its title.
    assert client.delete(f"/items/{item_id}", headers=seller).status_code == 204
    [after] = client.get("/conversations", headers=buyer).json()
    assert after["listing_id"] is None and after["title"] == "White jalabiya, worn twice" and not after["open"]


def test_read_marks_never_go_back_or_past_the_last_message(client, people):
    seller, buyer, reviewer = people
    listing_id, _ = published(client, seller, reviewer)
    conversation = start(client, buyer, listing_id)
    send(client, buyer, conversation["id"], "Second")
    url = f"/conversations/{conversation['id']}/read"
    assert client.post(url, json={"up_to": 99}, headers=seller).json()["unread"] == 0
    send(client, buyer, conversation["id"], "Third")
    assert client.post(url, json={"up_to": 1}, headers=seller).json()["unread"] == 1


def test_new_messages_can_be_fetched_after_the_last_one_seen(client, people):
    seller, buyer, reviewer = people
    listing_id, _ = published(client, seller, reviewer)
    conversation = start(client, buyer, listing_id, "one")
    for body in ("two", "three"):
        assert send(client, buyer, conversation["id"], body).status_code == 201
    url = f"/conversations/{conversation['id']}"
    assert [m["body"] for m in client.get(url, params={"after": 1}, headers=seller).json()["messages"]] == \
        ["two", "three"]
    assert [m["body"] for m in client.get(url, params={"limit": 2}, headers=seller).json()["messages"]] == \
        ["two", "three"]
    assert client.get(url, params={"after": 3}, headers=seller).json()["messages"] == []


def test_an_account_sends_at_most_thirty_messages_an_hour(client, people, monkeypatch):
    seller, buyer, reviewer = people
    listing_id, _ = published(client, seller, reviewer)
    conversation = start(client, buyer, listing_id)
    for n in range(conversations.MESSAGES_PER_HOUR - 1):
        assert send(client, buyer, conversation["id"], f"message {n}").status_code == 201
    refused = send(client, buyer, conversation["id"], "one too many")
    assert refused.status_code == 429 and 0 < int(refused.headers["Retry-After"]) <= 3601
    assert client.post("/conversations", json={"listing_id": listing_id, "body": "again"},
                       headers=buyer).status_code == 429
    # The seller has a limit of their own.
    assert send(client, seller, conversation["id"], "Slow down please").status_code == 201

    later = clock.now() + timedelta(hours=1, seconds=1)
    monkeypatch.setattr(clock, "now", lambda: later)
    assert send(client, buyer, conversation["id"], "an hour later").status_code == 201


def test_an_account_starts_at_most_ten_conversations_a_day(client, people, monkeypatch):
    seller, buyer, reviewer = people
    listings = [published(client, seller, reviewer, title=f"Thobe {n}")[0]
                for n in range(conversations.CONVERSATIONS_PER_DAY + 1)]
    for listing_id in listings[:-1]:
        start(client, buyer, listing_id)
    refused = client.post("/conversations", json={"listing_id": listings[-1], "body": "hi"}, headers=buyer)
    assert refused.status_code == 429 and int(refused.headers["Retry-After"]) > 3600
    # A conversation already started takes more messages.
    assert start(client, buyer, listings[0], "more")["message_count"] == 2

    later = clock.now() + timedelta(days=1, seconds=1)
    monkeypatch.setattr(clock, "now", lambda: later)
    start(client, buyer, listings[-1])


def test_deleting_an_account_deletes_its_conversations_for_both_sides(client, people):
    seller, buyer, reviewer = people
    listing_id, _ = published(client, seller, reviewer)
    start(client, buyer, listing_id)
    assert client.get("/conversations/unread", headers=seller).json() == {"unread": 1}
    assert client.delete("/me", headers=buyer).status_code == 204
    assert client.get("/conversations", headers=seller).json() == []
    assert client.get("/conversations/unread", headers=seller).json() == {"unread": 0}


def test_the_export_holds_the_persons_conversations_and_messages(client, people):
    seller, buyer, reviewer = people
    listing_id, _ = published(client, seller, reviewer)
    conversation = start(client, buyer, listing_id, "Is it still available?")
    send(client, seller, conversation["id"], "Yes.")
    export = client.get("/me/export", headers=seller).json()
    assert [(c["id"], c["role"], c["title"]) for c in export["conversations"]] == \
        [(conversation["id"], "seller", "White jalabiya, worn twice")]
    assert [(m["n"], m["mine"], m["body"]) for m in export["conversation_messages"]] == \
        [(1, False, "Is it still available?"), (2, True, "Yes.")]
    other = client.get("/me/export", headers=reviewer).json()
    assert other["conversations"] == [] and other["conversation_messages"] == []
