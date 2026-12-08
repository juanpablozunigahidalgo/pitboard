"""Site clock.

The desk thinks in mine-site time, not in the laptop's timezone. Naive
datetimes that arrive from the form are read as site wall time.
"""

from datetime import datetime
from zoneinfo import ZoneInfo


def now_at_site(tz_name: str) -> datetime:
    return datetime.now(ZoneInfo(tz_name))


def ensure_site_zone(value: datetime | None, tz_name: str) -> datetime | None:
    if value is None:
        return None
    zone = ZoneInfo(tz_name)
    if value.tzinfo is None:
        return value.replace(tzinfo=zone)
    return value.astimezone(zone)
