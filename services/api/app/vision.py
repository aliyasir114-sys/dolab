"""Recognising an item's type from its photo (W2; docs/proposals/type-recognition.md, part 5a;
Ali, 2026-12-27: "start with the type only").

Off unless the server names a provider (DOLAB_VISION_PROVIDER). No real provider is wired yet:
Ali chooses one first (decision T-Q2), with its price and its terms on keeping and training on
photos. Until then the only provider is "fake", for tests and development, and production
refuses it. Each provider gets the photo's bytes once, in memory, and answers with a type from
the quick list (app.item_types) and a confidence; anything else is no answer.

The person asks for it photo by photo (`type=true` on /photos/analyze): the apps ask them once
before sending any photo to a provider, and remember the answer on the device. A guess is only a
suggestion: the person confirms or changes the type before the item is saved (as with colours, W4).

Limits, across every server instance (app.ratelimit): DOLAB_VISION_PER_HOUR guesses per account
(20) and DOLAB_VISION_GLOBAL_PER_HOUR in all (200), so a cost can never run away. Over a limit
the answer says so and the type is left to the person.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Protocol

from . import config
from .item_types import TYPES
from .ratelimit import _Key, _forget, _hash, _others, _record

KEYS = frozenset(t.key for t in TYPES)


@dataclass(frozen=True)
class TypeGuess:
    type_key: str
    confidence: float


class Provider(Protocol):
    def guess_type(self, image: bytes) -> TypeGuess | None: ...


class ProviderUnavailable(Exception):
    """The provider did not answer (network, quota, an error on its side)."""


class FakeProvider:
    """For tests and development only: answers what it is told to (or nothing)."""

    answer: TypeGuess | None = TypeGuess("shirt", 0.9)
    fail = False
    seen: list[int] = []

    def guess_type(self, image: bytes) -> TypeGuess | None:
        if self.fail:
            raise ProviderUnavailable("fake provider told to fail")
        FakeProvider.seen.append(len(image))
        return self.answer


PROVIDERS: dict[str, type] = {"fake": FakeProvider}


def provider() -> Provider | None:
    name = config.settings.vision_provider
    return PROVIDERS[name]() if name else None


def available() -> bool:
    return bool(config.settings.vision_provider)


_WINDOW = timedelta(hours=1)


def _take_turn(user_id: str) -> list[str] | None:
    """Count one guess for this account and in all. None, and nothing counted, over a limit."""
    mine = _Key("vision_user", _hash("vision_user", user_id), _hash("subject_user", user_id))
    everyone = _Key("vision_all", _hash("vision_all", "all"), _hash("subject_user", "all"))
    now, ids = _record([mine, everyone])
    since = now - _WINDOW
    if (len(_others(mine, ids[0], since)) >= config.settings.vision_per_hour
            or len(_others(everyone, ids[1], since)) >= config.settings.vision_global_per_hour):
        _forget(ids)
        return None
    return ids


def guess(user_id: str, image: bytes) -> tuple[str, TypeGuess | None]:
    """(status, guess). status: off, limited, unavailable, unknown (no type from the list) or ok."""
    chosen = provider()
    if chosen is None:
        return "off", None
    turn = _take_turn(user_id)
    if turn is None:
        return "limited", None
    try:
        answer = chosen.guess_type(image)
    except ProviderUnavailable:
        _forget(turn)  # a failure does not use up the person's hour
        return "unavailable", None
    if answer is None or answer.type_key not in KEYS:
        return "unknown", None
    return "ok", TypeGuess(answer.type_key, round(min(1.0, max(0.0, answer.confidence)), 2))
