"""The stylist's daily outfits (PRD 4.3; phase 3, docs/proposals/phase-3-stylist.md).

Plain rules, no machine learning (S10). Every suggestion can be explained by the reasons it
carries (S9), and none of them is the weather, which the stylist does not know.

1. Pieces: the person's available items (S1) whose type is on the quick-pick list
   (app.item_types) and suits the occasion (S2). An item with a type the person typed is left out
   and counted, so the screens can say how many.
2. Bases: each full piece (jalabiya, toob, abaya, dress), and each top with each bottom whose
   colours do not clash.
3. Each base gets the best shoes for its colours, and a head piece and a bag when they suit it.
   A base without shoes, or a top or a bottom alone, is an outfit that lacks a piece (S3).
4. Colours, by the keys of the photo palette (app.photo_analysis.PALETTE): black, grey, white,
   beige, navy and brown go with anything; one other colour with them is best; two different
   ones clash. A colour name not in the palette says nothing either way.
5. Score: colours, plus each piece not worn lately (S7, the account's unworn rule), minus pieces
   worn today or yesterday, plus a small number from the day and the outfit, so the order changes
   from one day to the next but not within a day.
6. Left out (S5): an outfit whose base was worn together on a day in the last 14 days, and one
   turned down in the last 30.
7. Three outfits (S1), best first, with no base piece in two of them; complete ones before those
   that lack a piece.
"""
import hashlib
from dataclasses import dataclass, field
from datetime import date, timedelta

from . import unworn
from .item_types import HEAD_NOT_WITH, ItemType, type_of
from .photo_analysis import PALETTE

COUNT = 3
WORN_DAYS = 14
DISMISSED_DAYS = 30
NEUTRAL_COLOURS = frozenset({"black", "grey", "white", "beige", "navy", "brown"})

_COLOUR_KEYS = {name.strip().casefold(): key for key, ar, en, _points in PALETTE for name in (key, ar, en)}


def colour_key(name: str | None) -> str | None:
    """The palette key of a colour name in either language (or the key itself), or None."""
    return _COLOUR_KEYS.get(name.strip().casefold()) if name else None


def signature(item_ids) -> str:
    """The name of an outfit: a hash of its items' ids, the same in any order."""
    return hashlib.sha256(",".join(sorted(item_ids)).encode()).hexdigest()


@dataclass(frozen=True)
class Piece:
    id: str
    type: ItemType
    colour: str | None
    since: date  # unworn.since: the day its time without wearing counts from
    last_worn: date | None


@dataclass
class Outfit:
    base: tuple[Piece, ...]
    extras: list[Piece] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    score: float = 0.0
    reasons: list[dict] = field(default_factory=list)

    @property
    def pieces(self) -> list[Piece]:
        return [*self.base, *self.extras]

    @property
    def id(self) -> str:
        return signature(p.id for p in self.base)

    @property
    def complete(self) -> bool:
        return not self.missing


@dataclass
class Suggestions:
    outfits: list[Outfit]
    left_out: int  # available items whose type is not on the list


def _accents(pieces) -> set[str]:
    return {p.colour for p in pieces if p.colour and p.colour not in NEUTRAL_COLOURS}


def _clash(pieces) -> bool:
    return len(_accents(pieces)) > 1


def _jitter(seed: str, key: str) -> float:
    return int(hashlib.sha256(f"{seed}:{key}".encode()).hexdigest()[:8], 16) / 0xFFFFFFFF


def suggest(items, *, occasion: str, today: date, timezone: str, unworn_days: int, seed: str,
            worn_days: dict[date, set[str]], dismissed: set[str]) -> Suggestions:
    """Up to COUNT outfits for the occasion. items are the person's items (any status);
    worn_days holds, for each of the last WORN_DAYS days, the ids of the items worn that day;
    dismissed holds the signatures turned down in the last DISMISSED_DAYS days."""
    pieces: list[Piece] = []
    left_out = 0
    for item in items:
        if item.status != "available":
            continue
        kind = type_of(item.category)
        if kind is None:
            left_out += 1
            continue
        if occasion not in kind.occasions:
            continue
        pieces.append(Piece(item.id, kind, colour_key(item.primary_color),
                            unworn.since(item.last_worn_at, item.added_at, timezone), item.last_worn_at))

    by_role: dict[str, list[Piece]] = {}
    for piece in pieces:
        by_role.setdefault(piece.type.role, []).append(piece)
    tops, bottoms = by_role.get("top", []), by_role.get("bottom", [])

    bases: list[tuple[tuple[Piece, ...], list[str]]] = [((p,), []) for p in by_role.get("full", [])]
    bases += [((t, b), []) for t in tops for b in bottoms if not _clash((t, b))]
    if not bottoms:
        bases += [((t,), ["bottom"]) for t in tops]
    if not tops:
        bases += [((b,), ["top"]) for b in bottoms]

    worn_together = [ids for ids in worn_days.values()]
    neglected_limit = today - timedelta(days=unworn_days) if unworn_days > 0 else None

    def best(candidates: list[Piece], outfit: list[Piece], seed_key: str) -> Piece | None:
        fitting = [c for c in candidates if not _clash([*outfit, c])]
        if not fitting:
            return None
        return max(fitting, key=lambda c: (c.colour is not None and c.colour in _accents(outfit),
                                           c.colour in NEUTRAL_COLOURS, _jitter(seed, seed_key + c.id)))

    outfits: list[Outfit] = []
    for base, missing in bases:
        ids = {p.id for p in base}
        name = signature(ids)
        if name in dismissed or any(ids <= worn for worn in worn_together):
            continue
        outfit = Outfit(base, missing=list(missing))
        feet = best(by_role.get("feet", []), list(base), name)
        if feet is not None:
            outfit.extras.append(feet)
        elif by_role.get("feet"):
            outfit.extras.append(by_role["feet"][0])  # every pair clashes: still worn, scored lower
        else:
            outfit.missing.append("feet")
        base_keys = {p.type.key for p in base}
        heads = [h for h in by_role.get("head", []) if not HEAD_NOT_WITH.get(h.type.key, frozenset()) & base_keys]
        for extra in (best(heads, outfit.pieces, name), best(by_role.get("bag", []), outfit.pieces, name)):
            if extra is not None:
                outfit.extras.append(extra)
        _score(outfit, occasion=occasion, today=today, neglected_limit=neglected_limit, seed=seed)
        outfits.append(outfit)

    outfits.sort(key=lambda o: (o.complete, o.score), reverse=True)
    chosen: list[Outfit] = []
    used: set[str] = set()
    for outfit in outfits:
        if len(chosen) == COUNT:
            break
        if used & {p.id for p in outfit.base}:
            continue
        chosen.append(outfit)
        used |= {p.id for p in outfit.base}
    return Suggestions(chosen, left_out)


def _score(outfit: Outfit, *, occasion: str, today: date, neglected_limit: date | None, seed: str) -> None:
    pieces = outfit.pieces
    accents = _accents(pieces)
    reasons: list[dict] = [{"code": "occasion", "occasion": occasion}]
    score = 0.0
    if len(accents) > 1:
        score -= 3
    elif len(accents) == 1:
        colour = next(iter(accents))
        score += 3
        same = sum(1 for p in pieces if p.colour == colour) > 1
        reasons.append({"code": "same_colour" if same else "one_colour", "colour": colour})
    elif all(p.colour for p in pieces):
        score += 2
        reasons.append({"code": "neutrals"})
    for piece in pieces:
        if neglected_limit is not None and piece.since <= neglected_limit:
            score += 2
            reasons.append({"code": "not_worn_lately", "item_id": piece.id, "days": (today - piece.since).days})
        if piece.last_worn is not None and piece.last_worn >= today - timedelta(days=1):
            score -= 2
    outfit.score = score + _jitter(seed, outfit.id)
    outfit.reasons = reasons
