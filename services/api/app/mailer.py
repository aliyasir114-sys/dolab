"""Outgoing email.

Two mailers, chosen from the settings at start-up:
- SmtpMailer, when DOLAB_SMTP_HOST is set (notice #127): Mailpit for the local staging, Amazon SES
  SMTP later. One connection per message, a 10-second timeout, TLS as configured.
- MemoryMailer otherwise: messages stay in memory (tests read them from there); development also
  prints them to its log so a reset code can be used locally. Staging and production print nothing.

The reset email is sent after the response (a background task, app/routers/auth.py), so the
forgot-password response time does not depend on whether the email is registered. A failure is
logged by its error class only: never the address, the subject or the code. Nothing is retried;
the user can ask for a new code.
"""
import logging
import smtplib
import ssl
from dataclasses import dataclass, field
from email.message import EmailMessage
from email.utils import formatdate, make_msgid, parseaddr

from .config import Settings, settings
from .email_templates import password_reset

log = logging.getLogger("dolab.mail")

SMTP_TIMEOUT_SECONDS = 10


@dataclass
class Message:
    to: str
    subject: str
    body: str  # the plain-text part
    html: str = ""  # the HTML part, same content (app/email_templates.py)


@dataclass
class MemoryMailer:
    sent: list[Message] = field(default_factory=list)

    def send(self, to: str, subject: str, body: str, html: str = "") -> None:
        self.sent.append(Message(to, subject, body, html))
        if settings.environment == "production":
            log.error("email provider not configured; message to a user was not delivered")
        elif settings.environment == "development":
            log.warning("DEV MAIL to %s: %s\n%s", to, subject, body)


class SmtpMailer:
    def __init__(self, config: Settings) -> None:
        self.config = config

    def build(self, to: str, subject: str, body: str, html: str = "") -> EmailMessage:
        message = EmailMessage()
        message["From"] = self.config.mail_from
        message["To"] = to
        message["Subject"] = subject
        message["Date"] = formatdate(usegmt=True)  # UTC (Ali, 2026-12-08)
        message["Message-ID"] = make_msgid(domain=parseaddr(self.config.mail_from)[1].rsplit("@", 1)[1])
        # Out-of-office replies and similar should not answer it (RFC 3834).
        message["Auto-Submitted"] = "auto-generated"
        message.set_content(body)
        if html:
            message.add_alternative(html, subtype="html")
        return message

    def send(self, to: str, subject: str, body: str, html: str = "") -> None:
        message = self.build(to, subject, body, html)
        c = self.config
        if c.smtp_tls == "tls":
            server = smtplib.SMTP_SSL(c.smtp_host, c.smtp_port, timeout=SMTP_TIMEOUT_SECONDS,
                                      context=ssl.create_default_context())
        else:
            server = smtplib.SMTP(c.smtp_host, c.smtp_port, timeout=SMTP_TIMEOUT_SECONDS)
        with server:
            if c.smtp_tls == "starttls":
                server.starttls(context=ssl.create_default_context())
            if c.smtp_user:
                server.login(c.smtp_user, c.smtp_password)
            server.send_message(message)


mailer: MemoryMailer | SmtpMailer = SmtpMailer(settings) if settings.smtp_host else MemoryMailer()


def send_password_reset(email: str, token: str, locale: str) -> None:
    message = password_reset(token, locale, settings.reset_minutes, settings.web_url)
    try:
        mailer.send(email, message.subject, message.text, message.html)
    except Exception as error:  # noqa: BLE001 - runs after the response; nothing to answer
        log.error("reset email not sent: %s", type(error).__name__)
