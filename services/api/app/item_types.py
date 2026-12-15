"""The quick-pick item types (phase 2, part 2d; decision D2-Q1) as the stylist reads them
(phase 3, docs/proposals/phase-3-stylist.md).

An item keeps its type as a name in the language of the screen it was saved from, as typed types
always have. The same list, with the same keys and names, is in apps/web/lib/item-types.ts and
apps/mobile/lib/items/item_types.dart. A type the person typed that is not on the list has no key:
the stylist leaves that item out and says so.

role: where the piece goes in an outfit.
  full: a piece worn on its own over the body (jalabiya, toob, abaya, dress)
  top, bottom: worn together
  feet: shoes or sandals, needed for a complete outfit
  head: optional, and only with what it is worn with
  bag: optional
  layer: a jacket or sweater; not added, since the stylist does not know the weather (S9)
occasions: where the stylist suggests it (S2). "daily" takes every type.
"""
from dataclasses import dataclass

OCCASIONS = ("daily", "work", "event", "travel")


@dataclass(frozen=True)
class ItemType:
    key: str
    ar: str
    en: str
    role: str
    occasions: frozenset[str]


_ALL = frozenset(OCCASIONS)
_SMART = frozenset({"daily", "work", "event", "travel"})
_CASUAL = frozenset({"daily", "travel"})

TYPES: tuple[ItemType, ...] = (
    ItemType("shirt", "قميص", "Shirt", "top", _SMART),
    ItemType("tshirt", "تيشيرت", "T-shirt", "top", _CASUAL),
    ItemType("trousers", "بنطلون", "Trousers", "bottom", _SMART),
    ItemType("jeans", "جينز", "Jeans", "bottom", _CASUAL),
    ItemType("jalabiya", "جلابية", "Jalabiya", "full", _ALL),
    ItemType("toob", "توب", "Toob", "full", _ALL),
    ItemType("abaya", "عباية", "Abaya", "full", _ALL),
    ItemType("dress", "فستان", "Dress", "full", frozenset({"daily", "work", "event"})),
    ItemType("skirt", "تنورة", "Skirt", "bottom", frozenset({"daily", "work", "event"})),
    ItemType("jacket", "جاكيت", "Jacket", "layer", _ALL),
    ItemType("sweater", "سويتر", "Sweater", "layer", _ALL),
    ItemType("headscarf", "طرحة", "Headscarf", "head", _ALL),
    ItemType("imma", "عِمّة", "Imma", "head", frozenset({"daily", "work", "event"})),
    ItemType("cap", "طاقية", "Cap", "head", _ALL),
    ItemType("shoes", "حذاء", "Shoes", "feet", _ALL),
    ItemType("sandals", "صندل", "Sandals", "feet", _CASUAL),
    ItemType("bag", "شنطة", "Bag", "bag", _ALL),
)

# Head pieces worn only with some bases: an imma or a cap with a jalabiya or with a top and a
# bottom, never with a toob, an abaya, a dress or a skirt.
HEAD_NOT_WITH = {"imma": frozenset({"toob", "abaya", "dress", "skirt"}),
                 "cap": frozenset({"toob", "abaya", "dress", "skirt"})}


def _fold(text: str) -> str:
    # Case and the shadda/short vowels the list's Arabic names may or may not carry ("عِمّة").
    return "".join(ch for ch in text.strip().casefold() if not "ً" <= ch <= "ْ")


_BY_NAME = {_fold(name): t for t in TYPES for name in (t.key, t.ar, t.en)}


def type_of(category: str) -> ItemType | None:
    """The list's type for an item's category, in either language, or None."""
    return _BY_NAME.get(_fold(category))
