"""World Heritage (PRD 4.6, H1 and H2; phase 6, notice #210): reviewed files, read and checked,
served to anyone signed in, with an ETag for the Android app's copy."""
import json

import pytest
from pydantic import ValidationError

from app import heritage

DRESS = {
    "key": "jalabiya",
    "name": {"ar": "الجلابية", "en": "Jalabiya"},
    "origin": {"ar": "لباس رجالي واسع.", "en": "A loose men's robe."},
    "occasions": {"ar": "كل يوم، والجمعة، والأعياد.", "en": "Every day, Fridays and feasts."},
    "how_to_wear": {"ar": "تُلبس مع عمامة ومركوب.", "en": "Worn with a turban and leather slippers."},
    "sources": [{"title": "A museum page", "url": "https://example.org/jalabiya"}],
}


def write(folder, code, dresses):
    (folder / f"{code}.json").write_text(json.dumps({"country": code, "dresses": dresses}, ensure_ascii=False),
                                         encoding="utf-8")


@pytest.fixture
def content(tmp_path, monkeypatch):
    write(tmp_path, "SD", [DRESS])
    write(tmp_path, "JP", [{**DRESS, "key": "kimono", "name": {"ar": "الكيمونو", "en": "Kimono"}}])
    monkeypatch.setattr(heritage, "content", lambda: heritage.read(tmp_path))
    return tmp_path


def test_every_file_in_the_repository_is_complete():
    """The reviewed content itself: every file reads, in both languages, each dress with a source."""
    found = heritage.read()
    for code, country in found.countries.items():
        assert country.country == code
        for dress in country.dresses:
            assert dress.sources, (code, dress.key)


def test_the_list_names_each_country_and_its_dresses(client, signup, content):
    headers = signup()
    answer = client.get("/heritage", headers=headers)
    assert answer.status_code == 200
    body = answer.json()
    assert [c["country"] for c in body["countries"]] == ["JP", "SD"]
    assert body["countries"][1]["dresses"] == [{"key": "jalabiya", "name": DRESS["name"]}]
    assert answer.headers["ETag"] == f'"{body["version"]}"'
    assert client.get("/heritage").status_code == 401


def test_a_country_has_every_field_with_its_sources(client, signup, content):
    headers = signup()
    body = client.get("/heritage/sd", headers=headers).json()
    assert body == {"country": "SD", "dresses": [DRESS]}
    assert client.get("/heritage/FR", headers=headers).status_code == 404
    everything = client.get("/heritage/all", headers=headers).json()
    assert [c["country"] for c in everything["countries"]] == ["JP", "SD"]
    assert everything["countries"][1] == body


def test_the_copy_on_a_phone_is_asked_for_again_only_when_it_changed(client, signup, content):
    headers = signup()
    tag = client.get("/heritage/all", headers=headers).headers["ETag"]
    for path in ("/heritage", "/heritage/all", "/heritage/SD"):
        again = client.get(path, headers={**headers, "If-None-Match": tag})
        assert again.status_code == 304 and again.headers["ETag"] == tag and not again.content, path
    write(content, "GH", [{**DRESS, "key": "kente", "name": {"ar": "الكينتي", "en": "Kente"}}])
    changed = client.get("/heritage/all", headers={**headers, "If-None-Match": tag})
    assert changed.status_code == 200 and changed.headers["ETag"] != tag


@pytest.mark.parametrize("change, message", [
    ({"sources": []}, "at least 1"),
    ({"sources": [{"title": "W", "url": "https://ar.wikipedia.org/wiki/x"}]}, "Wikipedia"),
    ({"sources": [{"title": "W", "url": "http://example.org/x"}]}, "https"),
    ({"name": {"ar": "Jalabiya", "en": "Jalabiya"}}, "no Arabic letters"),
    ({"name": {"ar": "الجلابية", "en": "الجلابية"}}, "has Arabic letters"),
    ({"origin": {"ar": "أصل"}}, "Field required"),
    ({"key": "Jalabiya"}, "pattern"),
    ({"photo": "x.jpg"}, "Extra inputs"),
])
def test_an_incomplete_entry_is_an_error_not_left_out(tmp_path, change, message):
    write(tmp_path, "SD", [{**DRESS, **change}])
    with pytest.raises(ValidationError, match=message):
        heritage.read(tmp_path)


def test_a_file_is_named_by_its_country_and_keys_are_unique(tmp_path):
    (tmp_path / "SS.json").write_text(json.dumps({"country": "SD", "dresses": [DRESS]}), encoding="utf-8")
    with pytest.raises(ValueError, match="named by its country"):
        heritage.read(tmp_path)
    (tmp_path / "SS.json").unlink()
    write(tmp_path, "SD", [DRESS, DRESS])
    with pytest.raises(ValidationError, match="share a key"):
        heritage.read(tmp_path)
