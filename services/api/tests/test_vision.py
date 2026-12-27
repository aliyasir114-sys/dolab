"""Type recognition from photos, part 5a (docs/proposals/type-recognition.md): off by default,
asked for photo by photo, a type from the quick list only, and hourly limits."""
import dataclasses
import io

import pytest
from PIL import Image

from app import config, vision
from app.config import _vision_provider, load_settings

BLUE = (30, 60, 160)


def photo() -> bytes:
    image = Image.new("RGB", (200, 200), (240, 240, 240))
    image.paste(Image.new("RGB", (120, 140), BLUE), (40, 30))
    out = io.BytesIO()
    image.save(out, "JPEG")
    return out.getvalue()


def analyze(client, headers, want_type=True):
    path = "/photos/analyze?type=true" if want_type else "/photos/analyze"
    return client.post(path, files={"file": ("p.jpg", photo(), "image/jpeg")}, headers=headers)


@pytest.fixture
def fake(monkeypatch):
    monkeypatch.setattr(config, "settings", dataclasses.replace(
        config.settings, vision_provider="fake", vision_per_hour=3, vision_global_per_hour=5))
    monkeypatch.setattr(vision.FakeProvider, "answer", vision.TypeGuess("jalabiya", 0.876))
    monkeypatch.setattr(vision.FakeProvider, "fail", False)
    monkeypatch.setattr(vision.FakeProvider, "seen", [])
    return vision.FakeProvider


def test_off_by_default_and_nothing_is_sent(client, signup):
    headers = signup()
    assert client.get("/photos/recognition", headers=headers).json() == {"available": False}
    answer = analyze(client, headers).json()
    assert answer["type_status"] == "off" and answer["type_key"] is None
    assert answer["colors"], "the colours are read as before"
    assert vision.FakeProvider.seen == []


def test_only_when_asked(client, signup, fake):
    headers = signup()
    assert client.get("/photos/recognition", headers=headers).json() == {"available": True}
    answer = analyze(client, headers, want_type=False).json()
    assert answer["type_status"] == "not_asked" and answer["type_key"] is None
    assert fake.seen == []


def test_a_type_from_the_list_with_its_confidence(client, signup, fake):
    headers = signup()
    answer = analyze(client, headers).json()
    assert (answer["type_status"], answer["type_key"], answer["type_confidence"]) == ("ok", "jalabiya", 0.88)
    assert len(fake.seen) == 1 and fake.seen[0] > 0


def test_a_type_off_the_list_is_no_answer(client, signup, fake, monkeypatch):
    headers = signup()
    monkeypatch.setattr(vision.FakeProvider, "answer", vision.TypeGuess("spacesuit", 0.99))
    assert analyze(client, headers).json()["type_status"] == "unknown"
    monkeypatch.setattr(vision.FakeProvider, "answer", None)
    assert analyze(client, headers).json()["type_status"] == "unknown"


def test_hourly_limits_per_account_and_in_all(client, signup, fake):
    first, second = signup("one@example.com"), signup("two@example.com")
    assert [analyze(client, first).json()["type_status"] for _ in range(4)] == ["ok", "ok", "ok", "limited"]
    # Five in all: the second account gets two, then everyone waits.
    assert [analyze(client, second).json()["type_status"] for _ in range(3)] == ["ok", "ok", "limited"]
    assert len(fake.seen) == 5


def test_a_provider_failure_does_not_use_up_the_hour(client, signup, fake, monkeypatch):
    headers = signup()
    monkeypatch.setattr(vision.FakeProvider, "fail", True)
    assert [analyze(client, headers).json()["type_status"] for _ in range(5)] == ["unavailable"] * 5
    monkeypatch.setattr(vision.FakeProvider, "fail", False)
    assert analyze(client, headers).json()["type_status"] == "ok"


def test_needs_a_sign_in(client):
    assert client.get("/photos/recognition").status_code == 401


def test_only_known_providers_and_never_fake_in_production(monkeypatch):
    monkeypatch.setenv("DOLAB_VISION_PROVIDER", "someone-else")
    with pytest.raises(RuntimeError, match="DOLAB_VISION_PROVIDER"):
        load_settings()
    monkeypatch.setenv("DOLAB_VISION_PROVIDER", "fake")
    with pytest.raises(RuntimeError, match="never production"):
        _vision_provider("production")
    assert _vision_provider("staging") == "fake"
    monkeypatch.setenv("DOLAB_VISION_PROVIDER", "")
    assert _vision_provider("production") == ""
