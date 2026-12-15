"""Unworn items (PRD W10; phase 2, part 2f).

An item is unworn when it is available and has not been worn for the account's `unworn_days`
or more: the last day it was worn, or, for an item never worn, the day it was added to DOLAB,
is that many days or more before today in the account's time zone. The day it was added says
only since when DOLAB knows the item, never how old the garment is. Only available items count:
one in the laundry, in repair or stored away is not waiting to be worn. `unworn_days` 0 turns
the list off.

The website asks the server (GET /items?unworn=true, /me/dashboard). The Android app applies
the same rule to the copy it holds (apps/mobile/lib/items/unworn.dart), with the phone's own
time zone for "today", so the two can differ by a day around midnight.
"""
from datetime import date, datetime, timedelta, timezone as utc_zone
from zoneinfo import ZoneInfo

DEFAULT_DAYS = 60
MAX_DAYS = 365
# The choices the screens offer; the API takes any whole number from 0 to MAX_DAYS.
CHOICES = (0, 14, 30, 60, 90, 180, 365)


def since(last_worn_on: date | None, added_at: datetime, timezone: str) -> date:
    """The day the item's time without wearing is counted from."""
    if last_worn_on is not None:
        return last_worn_on
    try:
        zone = ZoneInfo(timezone)
    except (KeyError, ValueError):
        zone = ZoneInfo("UTC")
    if added_at.tzinfo is None:  # SQLite gives back UTC times without their zone
        added_at = added_at.replace(tzinfo=utc_zone.utc)
    return added_at.astimezone(zone).date()


def is_unworn(status: str, last_worn_on: date | None, added_at: datetime, timezone: str, days: int,
              today: date) -> bool:
    if days <= 0 or status != "available":
        return False
    return since(last_worn_on, added_at, timezone) <= today - timedelta(days=days)
