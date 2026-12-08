"""Email over SMTP (notice #127): settings, the message, TLS and login, and failures."""
import email
import email.policy
import re
import socket
import threading
from datetime import timedelta
from dataclasses import replace

import pytest

from app import config, mailer as mailer_module
from app.config import settings
from app.email_templates import password_reset
from app.mailer import SmtpMailer

CODE = "Ab3_-xY9" * 5 + "Zz1"


class FakeSmtpServer:
    """Just enough SMTP for smtplib (no TLS): records the commands and every message."""

    def __init__(self) -> None:
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen()
        self.port = self.sock.getsockname()[1]
        self.commands: list[str] = []
        self.messages: list[bytes] = []
        self.thread = threading.Thread(target=self._serve, daemon=True)
        self.thread.start()

    def _serve(self) -> None:
        while True:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return
            with conn, conn.makefile("rb") as reader:
                conn.sendall(b"220 fake ESMTP\r\n")
                while line := reader.readline():
                    command = line.decode().strip()
                    self.commands.append(command.split(" ")[0].upper())
                    verb = command[:4].upper()
                    if verb == "EHLO":
                        conn.sendall(b"250-fake\r\n250 8BITMIME\r\n")
                    elif verb == "DATA":
                        conn.sendall(b"354 go on\r\n")
                        data = b""
                        while (chunk := reader.readline()) != b".\r\n":
                            data += chunk
                        self.messages.append(data)
                        conn.sendall(b"250 queued\r\n")
                    elif verb == "QUIT":
                        conn.sendall(b"221 bye\r\n")
                        break
                    else:
                        conn.sendall(b"250 ok\r\n")

    def close(self) -> None:
        self.sock.close()


@pytest.fixture
def smtp_server():
    server = FakeSmtpServer()
    yield server
    server.close()


def smtp_settings(port: int, **changes):
    values = dict(smtp_host="127.0.0.1", smtp_port=port, smtp_tls="none", smtp_user="", smtp_password="",
                  mail_from="DOLAB <no-reply@dolab.example>")
    values.update(changes)
    return replace(settings, **values)


def test_a_reset_email_goes_out_with_both_parts(smtp_server):
    reset = password_reset(CODE, "ar", 30)
    SmtpMailer(smtp_settings(smtp_server.port)).send("ali@example.com", reset.subject, reset.text, reset.html)
    assert len(smtp_server.messages) == 1
    sent = email.message_from_bytes(smtp_server.messages[0], policy=email.policy.default)
    assert sent["From"] == "DOLAB <no-reply@dolab.example>"
    assert sent["To"] == "ali@example.com"
    assert sent["Subject"] == reset.subject  # Arabic, encoded and decoded intact
    assert sent["Auto-Submitted"] == "auto-generated"
    assert sent["Date"].datetime.utcoffset() == timedelta(0)  # UTC
    assert re.fullmatch(r"<[^@>]+@dolab\.example>", sent["Message-ID"])
    assert sent.get_content_type() == "multipart/alternative"
    text, html = (part.get_content() for part in sent.iter_parts())
    assert CODE in text.splitlines()
    assert html.replace("<wbr>", "").count(CODE) == 1
    assert smtp_server.commands[-1] == "QUIT"


class RecordingSmtp:
    calls: list = []

    def __init__(self, host, port, timeout=None, context=None):
        RecordingSmtp.calls.append(("connect", type(self).__name__, host, port, timeout, context is not None))

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        RecordingSmtp.calls.append(("quit",))

    def starttls(self, context=None):
        RecordingSmtp.calls.append(("starttls", context.verify_mode.name, context.check_hostname))

    def login(self, user, password):
        RecordingSmtp.calls.append(("login", user, password))

    def send_message(self, message):
        RecordingSmtp.calls.append(("send", message["To"]))


class RecordingSmtpSsl(RecordingSmtp):
    pass


@pytest.fixture
def recording(monkeypatch):
    RecordingSmtp.calls = []
    monkeypatch.setattr(mailer_module.smtplib, "SMTP", RecordingSmtp)
    monkeypatch.setattr(mailer_module.smtplib, "SMTP_SSL", RecordingSmtpSsl)
    return RecordingSmtp.calls


def test_starttls_verifies_the_certificate_then_logs_in(recording):
    c = smtp_settings(587, smtp_host="email-smtp.example.com", smtp_tls="starttls", smtp_user="u", smtp_password="p")
    SmtpMailer(c).send("a@example.com", "s", "b")
    assert recording == [
        ("connect", "RecordingSmtp", "email-smtp.example.com", 587, 10, False),
        ("starttls", "CERT_REQUIRED", True),
        ("login", "u", "p"),
        ("send", "a@example.com"),
        ("quit",),
    ]


def test_implicit_tls(recording):
    SmtpMailer(smtp_settings(465, smtp_host="mail.example.com", smtp_tls="tls")).send("a@example.com", "s", "b")
    assert recording[0] == ("connect", "RecordingSmtpSsl", "mail.example.com", 465, 10, True)
    assert ("starttls", "CERT_REQUIRED", True) not in recording
    assert not [c for c in recording if c[0] == "login"]


def test_a_failure_is_logged_without_the_address_or_the_code(monkeypatch, caplog):
    def refuse(*args, **kwargs):
        raise ConnectionRefusedError("refused")

    monkeypatch.setattr(mailer_module.mailer, "send", refuse)
    mailer_module.send_password_reset("secret-person@example.com", CODE, "en")  # does not raise
    assert "reset email not sent: ConnectionRefusedError" in caplog.text
    assert "secret-person" not in caplog.text and CODE not in caplog.text


def test_the_email_is_sent_after_the_response(client, monkeypatch):
    """The forgot-password route hands the email to a background task: the response is built
    before the mailer runs."""
    order = []
    real = mailer_module.mailer.send

    def send(*args, **kwargs):
        order.append("send")
        return real(*args, **kwargs)

    monkeypatch.setattr(mailer_module.mailer, "send", send)
    from app.routers import auth

    real_route = auth.forgot_password

    assert client.post("/auth/register", json={"email": "bg@example.com", "password": "a-long-password", "locale": "ar"}).status_code == 201
    response = client.post("/auth/password/forgot", json={"email": "bg@example.com"})
    order.append("response")
    assert response.status_code == 202
    assert order == ["send", "response"]  # TestClient runs background tasks before it returns
    import inspect

    source = inspect.getsource(real_route)
    assert "background.add_task(send_password_reset" in source
    assert "\n    send_password_reset(" not in source


# --- settings ------------------------------------------------------------------------------

SMTP_ENV = ("DOLAB_SMTP_HOST", "DOLAB_SMTP_PORT", "DOLAB_SMTP_TLS", "DOLAB_SMTP_USER", "DOLAB_SMTP_PASSWORD", "DOLAB_MAIL_FROM")


@pytest.fixture
def env(monkeypatch):
    for name in SMTP_ENV:
        monkeypatch.delenv(name, raising=False)

    def set_env(**values):
        for name, value in values.items():
            monkeypatch.setenv(name, value)

    return set_env


def test_no_host_means_no_smtp(env):
    assert config._smtp_settings("production") == {}


def test_defaults_and_ports(env):
    env(DOLAB_SMTP_HOST="email-smtp.eu-central-1.amazonaws.com", DOLAB_MAIL_FROM="DOLAB <no-reply@dolab.app>",
        DOLAB_SMTP_USER="AKIA", DOLAB_SMTP_PASSWORD="secret")
    s = config._smtp_settings("production")
    assert (s["smtp_tls"], s["smtp_port"], s["mail_from"]) == ("starttls", 587, "DOLAB <no-reply@dolab.app>")
    env(DOLAB_SMTP_TLS="tls")
    assert config._smtp_settings("production")["smtp_port"] == 465


def test_local_mailpit(env):
    env(DOLAB_SMTP_HOST="mailpit", DOLAB_SMTP_PORT="1025", DOLAB_SMTP_TLS="none", DOLAB_MAIL_FROM="no-reply@dolab.local")
    s = config._smtp_settings("staging")
    assert (s["smtp_host"], s["smtp_port"], s["smtp_tls"]) == ("mailpit", 1025, "none")


@pytest.mark.parametrize("values, environment, message", [
    ({"DOLAB_SMTP_PORT": "587"}, "development", "DOLAB_SMTP_HOST is not"),
    ({"DOLAB_SMTP_HOST": "mail.example.com"}, "development", "DOLAB_MAIL_FROM"),
    ({"DOLAB_SMTP_HOST": "mail.example.com", "DOLAB_MAIL_FROM": "not an address"}, "development", "DOLAB_MAIL_FROM"),
    ({"DOLAB_SMTP_HOST": "mail.example.com", "DOLAB_MAIL_FROM": "a@b.co\nBcc: x@y.co"}, "development", "DOLAB_MAIL_FROM"),
    ({"DOLAB_SMTP_HOST": "mail example", "DOLAB_MAIL_FROM": "a@b.co"}, "development", "DOLAB_SMTP_HOST"),
    ({"DOLAB_SMTP_HOST": "m.example.com", "DOLAB_MAIL_FROM": "a@b.co", "DOLAB_SMTP_TLS": "ssl"}, "development", "DOLAB_SMTP_TLS"),
    ({"DOLAB_SMTP_HOST": "m.example.com", "DOLAB_MAIL_FROM": "a@b.co", "DOLAB_SMTP_TLS": "none"}, "production", "cannot be 'none'"),
    ({"DOLAB_SMTP_HOST": "m.example.com", "DOLAB_MAIL_FROM": "a@b.co", "DOLAB_SMTP_USER": "u"}, "development", "go together"),
    ({"DOLAB_SMTP_HOST": "m.example.com", "DOLAB_MAIL_FROM": "a@b.co", "DOLAB_SMTP_TLS": "none",
      "DOLAB_SMTP_USER": "u", "DOLAB_SMTP_PASSWORD": "p"}, "staging", "needs TLS"),
    ({"DOLAB_SMTP_HOST": "m.example.com", "DOLAB_MAIL_FROM": "a@b.co", "DOLAB_SMTP_PORT": "70000"}, "development", "65535"),
])
def test_refused(env, values, environment, message):
    env(**values)
    with pytest.raises(RuntimeError, match=message):
        config._smtp_settings(environment)
