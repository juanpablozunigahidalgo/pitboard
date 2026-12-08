"""Rules used when the model is off, down, or unreadable.

This is a safety net for a shift desk, not a second model. It lifts an
equipment id, a place, a clock time, and a few trade words. Anything subtle
stays in the title as the supervisor said it, with needs_review set, so a
person still has to accept the draft.

Relative times use the site clock passed in by the caller. "Before 6am" after
that hour has passed means 06:00 the next site day.
"""

import re
from datetime import datetime, time, timedelta

from app.domain.models import Category, Criterion, Priority, Safety, Source, Status, TaskIn

_CRITICAL = re.compile(r"safety[-\s]?critical|\bcritical\b|\basap\b|\burgent\b", re.IGNORECASE)
_HIGH = re.compile(r"\bhigh(?:\s+priority)?\b", re.IGNORECASE)
_LOW = re.compile(r"\blow(?:\s+priority)?\b|\bno rush\b|\bwhen you can\b", re.IGNORECASE)
_TIER_SAFETY = re.compile(
    r"\b(?:brakes?|steering|chocks?|isolations?|lockouts?)\b",
    re.IGNORECASE,
)
_TIER_ENVIRONMENT = re.compile(
    r"\buncontrolled\b|\bbreach\b|tailings dam",
    re.IGNORECASE,
)
_TIER_PRODUCTION = re.compile(
    r"\b(?:stops the pit|whole site|no spare|primary crusher|sag mill|main hoist)\b",
    re.IGNORECASE,
)
_TIER_COST = re.compile(
    r"\b(?:long[- ]lead|bull gear|gearbox)\b",
    re.IGNORECASE,
)
_HOURS = re.compile(r"(\d+(?:\.\d+)?)\s*hours?\b", re.IGNORECASE)
_WORD = re.compile(r"[a-z0-9]{4,}")

_COMPLIANCE = re.compile(r"\b(?:permits?|ptw|audits?|compliance|regulations?)\b", re.IGNORECASE)
_ENVIRONMENT = re.compile(r"\b(?:dust|spills?|tailings|environment)\b", re.IGNORECASE)
_SAFETY = re.compile(
    r"\b(?:safety|lockout|isolations?|chocks?|pre-start|prestart)\b",
    re.IGNORECASE,
)
_MAINTENANCE = re.compile(
    r"\b(?:brakes?|hoses?|welds?|inspected|inspect|inspection|repairs?|hydraulic|maintenance|shovels?)\b",
    re.IGNORECASE,
)
_PRODUCTION = re.compile(r"\b(?:dig|production|tonnes|ore|blasts?)\b", re.IGNORECASE)

_ASSET_PATTERNS = (
    re.compile(r"\b\d{3}[A-Z]\b", re.IGNORECASE),
    re.compile(r"\b[A-Z]{2,4}-\d{1,3}\b", re.IGNORECASE),
    re.compile(r"\b[A-Z]{2,4}\d{3,4}\b", re.IGNORECASE),
)
_NOT_ASSET_PREFIXES = {"PTW", "WO", "PR"}

_LOCATION_PATTERNS = (
    re.compile(r"\bbench\s+\d+\b", re.IGNORECASE),
    re.compile(r"\bhaul\s+road\s+\d+\b", re.IGNORECASE),
    re.compile(r"\bpark-?up\s+\d+\b", re.IGNORECASE),
    re.compile(r"\bramp\s+\d+\b", re.IGNORECASE),
    re.compile(r"\bpit\s+(?:north|south|east|west)\b", re.IGNORECASE),
    re.compile(r"\bworkshop\b", re.IGNORECASE),
    re.compile(r"\bplant\b", re.IGNORECASE),
)

_WEEKDAYS = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}
_CLOCK = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", re.IGNORECASE)
_CLOCK_24 = re.compile(r"\b([01]?\d|2[0-3]):([0-5]\d)\b")
_NEXT_DAY = re.compile(
    r"\bnext\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
    re.IGNORECASE,
)
_TITLE_PREFIX = re.compile(
    r"^(?:(?:hey|hi|please|ok|okay)[, ]+|(?:remind me to|can you|could you)\s+)",
    re.IGNORECASE,
)
_SHIFT_PREFIX = re.compile(r"^(?:night|day)\s+shift\s*[,:\-—]+\s*", re.IGNORECASE)
_TIME_PHRASE = re.compile(
    r"\bbefore\s+6\s*am\b"
    r"|\btomorrow(?:\s+at\s+noon)?\b"
    r"|\bnext\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b"
    r"|\bat\s+noon\b"
    r"|\b\d{1,2}(?::\d{2})?\s*(?:am|pm)\b"
    r"|\b(?:[01]?\d|2[0-3]):[0-5]\d\b",
    re.IGNORECASE,
)
_SAFETY_PHRASE = re.compile(r"safety[-\s]?critical", re.IGNORECASE)
_SHIFT_START = time(7, 0)


def rules_capture(text: str, now: datetime, excerpt: str | None = None) -> TaskIn:
    cleaned = " ".join(text.split())
    lower = cleaned.lower()
    priority = _priority(lower)
    criterion = _criterion(lower)
    safety = _safety(lower, priority)
    guide, heading, hours = _from_excerpt(cleaned, excerpt)
    asset = _asset(cleaned)
    report = structured_report(cleaned, asset)
    description = _line_value(report, "Description")
    return TaskIn(
        title=clean_title(description or cleaned),
        notes=report,
        status=Status.open,
        priority=priority,
        category=_category(lower),
        criterion=criterion,
        safety=safety,
        reason=_reason(priority, criterion),
        location=_location(cleaned),
        asset=asset,
        due_at=_due(lower, now),
        needs_review=True,
        source=Source.capture,
        guide=guide,
        guide_heading=heading,
        estimate_hours=hours,
    )


def structured_report(text: str, asset: str | None) -> str:
    """Line a radio note up as time, machine, description, and safety."""

    cleaned = " ".join(text.split())
    time_match = _TIME_PHRASE.search(cleaned)
    safety_match = _SAFETY_PHRASE.search(cleaned)
    time_phrase = time_match.group(0) if time_match else None
    safety_phrase = safety_match.group(0) if safety_match else None
    description = _description(cleaned, time_phrase, safety_phrase)
    return "\n".join(
        (
            f"Time: {time_phrase or 'Not said'}",
            f"Machine: {asset or 'Not said'}",
            f"Description: {description}",
            f"Safety: {safety_phrase or 'Not said'}",
        )
    )


def _line_value(report: str, label: str) -> str:
    prefix = f"{label}: "
    for line in report.splitlines():
        if line.startswith(prefix):
            return line[len(prefix) :].strip()
    return ""


def _description(cleaned: str, time_phrase: str | None, safety_phrase: str | None) -> str:
    text = _SHIFT_PREFIX.sub("", cleaned).strip()
    for phrase in (time_phrase, safety_phrase):
        if phrase:
            text = re.sub(re.escape(phrase), " ", text, count=1, flags=re.IGNORECASE)
    text = re.sub(r"\s*[,;]\s*", ", ", text)
    text = " ".join(text.split()).strip(" ,.;-—")
    return text or cleaned


def clean_title(text: str) -> str:
    title = " ".join(text.split())
    previous = None
    while previous != title:
        previous = title
        title = _TITLE_PREFIX.sub("", title).strip()
        title = _SHIFT_PREFIX.sub("", title).strip()
    title = title.strip(" .")
    if len(title) > 140:
        title = title[:137].rstrip() + "..."
    if not title:
        title = "Shift note"
    return title[0].upper() + title[1:]


def _priority(lower: str) -> Priority:
    if _CRITICAL.search(lower) or _tier_hit(lower) is not None:
        return Priority.critical
    if _HIGH.search(lower):
        return Priority.high
    if _LOW.search(lower):
        return Priority.low
    return Priority.medium


def _tier_hit(lower: str) -> Criterion | None:
    if _TIER_SAFETY.search(lower):
        return Criterion.safety
    if _TIER_ENVIRONMENT.search(lower):
        return Criterion.environment
    if _TIER_PRODUCTION.search(lower):
        return Criterion.production
    if _TIER_COST.search(lower):
        return Criterion.cost
    return None


def _safety(lower: str, priority: Priority) -> Safety:
    live = _TIER_SAFETY.search(lower) or re.search(r"safety[-\s]?critical", lower)
    if live:
        return Safety.live_risk
    if priority == Priority.high or _SAFETY.search(lower):
        return Safety.high
    if priority == Priority.low:
        return Safety.low
    return Safety.medium


def _criterion(lower: str) -> Criterion:
    hit = _tier_hit(lower)
    if hit is not None:
        return hit
    if _CRITICAL.search(lower) or _SAFETY.search(lower):
        return Criterion.safety
    if _ENVIRONMENT.search(lower):
        return Criterion.environment
    if _PRODUCTION.search(lower):
        return Criterion.production
    return Criterion.unset


def _reason(priority: Priority, criterion: Criterion) -> str:
    if priority == Priority.critical and criterion == Criterion.safety:
        return "This is an immediate safety threat on the mobile fleet."
    if priority == Priority.critical and criterion == Criterion.environment:
        return "An uncontrolled release would harm the environment or break a permit."
    if priority == Priority.critical and criterion == Criterion.production:
        return "Nothing stands in for this machine, so the pit stops now."
    if priority == Priority.critical and criterion == Criterion.cost:
        return "Leaving it running risks wrecking the machine or waiting on a long-lead part."
    if priority == Priority.low:
        return "The note says this can wait."
    if priority == Priority.high:
        return "This should not wait for the next shutdown, and it is not yet critical."
    return "The crew can work around this until the next planned window."


def _from_excerpt(note: str, excerpt: str | None) -> tuple[str | None, str | None, float | None]:
    if not excerpt or not excerpt.strip():
        return None, None, None
    if not _shares_topic(note, excerpt):
        return None, None, None
    lines = [line.strip() for line in excerpt.splitlines() if line.strip()]
    heading = lines[0][:120] if lines and len(lines[0]) <= 80 else None
    body = " ".join(lines)[:500]
    match = _HOURS.search(excerpt)
    hours = float(match.group(1)) if match and float(match.group(1)) <= 999 else None
    return body or None, heading, hours


def _shares_topic(note: str, excerpt: str) -> bool:
    text = excerpt.lower()
    return any(word in text for word in _WORD.findall(note.lower()))


def _category(lower: str) -> Category:
    # Permit and environment words win. They are the job, even if a truck is named.
    # A brake or hose job that is also called safety-critical stays maintenance.
    if _COMPLIANCE.search(lower):
        return Category.compliance
    if _ENVIRONMENT.search(lower):
        return Category.environment
    if _MAINTENANCE.search(lower):
        return Category.maintenance
    if _SAFETY.search(lower):
        return Category.safety
    if _PRODUCTION.search(lower):
        return Category.production
    return Category.uncategorized


def _asset(text: str) -> str | None:
    for pattern in _ASSET_PATTERNS:
        for match in pattern.finditer(text):
            token = match.group(0).upper()
            prefix = token.split("-", 1)[0]
            if prefix in _NOT_ASSET_PREFIXES:
                continue
            return token
    return None


def _location(text: str) -> str | None:
    for pattern in _LOCATION_PATTERNS:
        match = pattern.search(text)
        if match:
            return _pretty_place(match.group(0))
    return None


def _pretty_place(value: str) -> str:
    return " ".join(word.capitalize() for word in value.split())


def _due(lower: str, now: datetime) -> datetime | None:
    clock = _clock(lower)
    zone = now.tzinfo
    named_day = _NEXT_DAY.search(lower)
    if named_day:
        target = _WEEKDAYS[named_day.group(1).lower()]
        days_ahead = (target - now.weekday()) % 7
        if days_ahead == 0:
            days_ahead = 7
        day = now.date() + timedelta(days=days_ahead)
        return datetime.combine(day, clock or _SHIFT_START, tzinfo=zone)
    if re.search(r"\btomorrow\b", lower):
        day = now.date() + timedelta(days=1)
        return datetime.combine(day, clock or _SHIFT_START, tzinfo=zone)
    if clock is not None:
        candidate = datetime.combine(now.date(), clock, tzinfo=zone)
        if candidate <= now:
            candidate += timedelta(days=1)
        return candidate
    if re.search(r"\btonight\b", lower):
        evening = datetime.combine(now.date(), time(18, 0), tzinfo=zone)
        if evening <= now:
            evening += timedelta(days=1)
        return evening
    return None


def _clock(lower: str) -> time | None:
    if re.search(r"\bnoon\b", lower):
        return time(12, 0)
    if re.search(r"\bmidnight\b", lower):
        return time(0, 0)
    match = _CLOCK.search(lower)
    if match:
        hour = int(match.group(1))
        minute = int(match.group(2) or 0)
        if hour > 12 or minute > 59:
            return None
        if hour == 12:
            hour = 0
        if match.group(3).lower() == "pm":
            hour += 12
        return time(hour, minute)
    match = _CLOCK_24.search(lower)
    if match:
        return time(int(match.group(1)), int(match.group(2)))
    return None
