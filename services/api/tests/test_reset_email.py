"""The password-reset email template (app/email_templates.py, notice #123)."""
import re
from html.parser import HTMLParser

import pytest

from app import config
from app.email_templates import minutes_ar, minutes_en, password_reset

CODE = "Ab3_-xY9" * 5 + "Zz1"  # the shape of secrets.token_urlsafe(32): 43 characters


class Parsed(HTMLParser):
    def __init__(self, html: str):
        super().__init__()
        self.tags: list[str] = []
        self.attrs: list[tuple[str, str, str]] = []
        self.text: list[str] = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attrs += [(tag, k, v or "") for k, v in attrs]

    def handle_data(self, data):
        if data.strip():
            self.text.append(data.strip())


@pytest.mark.parametrize("locale, lang, direction", [("ar", "ar", "rtl"), ("en", "en", "ltr")])
def test_each_language_is_complete_and_points_the_right_way(locale, lang, direction):
    email = password_reset(CODE, locale, 30)
    assert email.html.startswith(f'<!DOCTYPE html>\n<html lang="{lang}" dir="{direction}">')
    assert CODE in email.text.splitlines()  # alone on its line, easy to copy
    parsed = Parsed(email.html.replace("<wbr>", ""))
    assert CODE in parsed.text
    # The code reads left to right in both languages.
    assert re.search(rf'<td dir="ltr"[^>]*>{re.escape(CODE)}</td>', email.html.replace("<wbr>", ""))
    # Every sentence of the plain-text part is in the HTML part too.
    for line in email.text.splitlines():
        if line and line != "-- ":
            assert line in parsed.text, line


def test_the_code_wraps_in_groups_and_copies_whole():
    html = password_reset(CODE, "ar", 30).html
    cell = re.search(r'<td dir="ltr"[^>]*>(.*?)</td>', html).group(1)
    groups = cell.split("<wbr>")
    assert "".join(groups) == CODE
    assert [len(g) for g in groups] == [11, 11, 11, 10]
    assert "overflow-wrap:anywhere" in html and "break-all" not in html


def test_arabic_for_an_unknown_language():
    assert password_reset(CODE, "fr", 30).html.startswith('<!DOCTYPE html>\n<html lang="ar"')


def test_only_the_design_system_colours():
    for locale in ("ar", "en"):
        html = password_reset(CODE, locale, 30, "https://dolab.app").html
        assert set(re.findall(r"#[0-9A-Fa-f]{6}", html)) <= {"#080808", "#F5F5F5", "#5E5E5E", "#D9D9D9"}
        assert not re.search(r"rgb|hsl|#[0-9A-Fa-f]{3}\b", html)


def test_nothing_loaded_from_elsewhere():
    for locale in ("ar", "en"):
        html = password_reset(CODE, locale, 30, "https://dolab.app").html
        parsed = Parsed(html)
        assert not {"img", "script", "link", "iframe", "style", "form", "object"} & set(parsed.tags)
        assert not [a for a in parsed.attrs if a[1] in ("src", "background", "srcset")]
        assert "url(" not in html and "@import" not in html
        # The only link is the reset page, with no code or token in it.
        assert [v for tag, k, v in parsed.attrs if k == "href"] == [f"https://dolab.app/{locale}/reset-password"]


def test_the_code_is_never_in_a_link():
    for locale in ("ar", "en"):
        email = password_reset(CODE, locale, 30, "https://dolab.app")
        for url in re.findall(r"https?://\S+", email.text + email.html):
            assert CODE not in url and "token" not in url and "code" not in url


def test_without_a_site_address_there_is_no_link():
    for locale in ("ar", "en"):
        email = password_reset(CODE, locale, 30)
        assert "href" not in email.html
        assert "http" not in email.text


def test_text_is_escaped():
    email = password_reset("<b>&", "en", 30, "https://dolab.app")
    assert "<b>&" not in email.html and "&lt;b&gt;&amp;" in email.html.replace("<wbr>", "")


@pytest.mark.parametrize("n, text", [
    (1, "دقيقة واحدة"), (2, "دقيقتين"), (3, "3 دقائق"), (10, "10 دقائق"), (11, "11 دقيقة"),
    (30, "30 دقيقة"), (100, "100 دقيقة"), (103, "103 دقائق"), (111, "111 دقيقة"),
])
def test_arabic_minutes(n, text):
    assert minutes_ar(n) == text
    assert text in password_reset(CODE, "ar", n).text


def test_english_minutes():
    assert minutes_en(1) == "1 minute" and minutes_en(30) == "30 minutes"
    assert "expires in 30 minutes" in password_reset(CODE, "en", 30).text


@pytest.mark.parametrize("raw, environment, expected", [
    ("", "production", ""),
    ("https://dolab.app/", "production", "https://dolab.app"),
    ("https://www.dolab.app", "staging", "https://www.dolab.app"),
    ("http://localhost:3000", "development", "http://localhost:3000"),
    ("http://localhost:3000", "staging", "http://localhost:3000"),  # the local staging (#129)
])
def test_web_url_accepted(raw, environment, expected):
    assert config._web_url(raw, environment) == expected


@pytest.mark.parametrize("raw, environment", [
    ("http://dolab.app", "production"),
    ("http://localhost:3000", "production"),
    ("https://dolab.app/ar", "production"),
    ("https://dolab.app?x=1", "production"),
    ("dolab.app", "development"),
    ("javascript:alert(1)", "development"),
])
def test_web_url_refused(raw, environment):
    with pytest.raises(RuntimeError, match="DOLAB_WEB_URL"):
        config._web_url(raw, environment)


def test_the_sent_email_has_both_parts(client):
    from app.mailer import mailer

    registered = client.post("/auth/register", json={"email": "mail@example.com", "password": "a-long-password", "locale": "ar"})
    assert registered.status_code == 201, registered.text
    client.post("/auth/password/forgot", json={"email": "mail@example.com"})
    message = mailer.sent[-1]
    assert message.subject == "رمز إعادة تعيين كلمة مرور دولاب"
    code = re.search(r"^([A-Za-z0-9_-]{30,})$", message.body, re.MULTILINE).group(1)
    assert code in message.html.replace("<wbr>", "")
