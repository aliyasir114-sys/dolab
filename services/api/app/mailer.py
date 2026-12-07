"""Outgoing email.

No email provider is wired yet. Messages are kept in memory (tests read them from there) and,
outside production, the reset link is printed to the server log so it can be used locally.
In production nothing is printed, so a real provider must be connected before launch.
"""
import logging
from dataclasses import dataclass, field

from .config import settings
from .email_templates import password_reset

log = logging.getLogger("dolab.mail")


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


mailer = MemoryMailer()


def send_password_reset(email: str, token: str, locale: str) -> None:
    message = password_reset(token, locale, settings.reset_minutes, settings.web_url)
    mailer.send(email, message.subject, message.text, message.html)
