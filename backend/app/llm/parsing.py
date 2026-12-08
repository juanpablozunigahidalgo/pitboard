"""Validate model JSON before it can become a draft.

A response that is not JSON, or that has no title, is rejected. The capture
service then builds a rules draft instead. A response that is JSON but has a
bad enum or a bad timestamp is kept, with needs_review forced on, because the
title is still usable and the supervisor is about to confirm it.

Status is ignored on purpose. A capture draft is always open. The model cannot
close work, invent an id, or mark a task as already done.
"""

import json
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from app.domain.models import Category, Criterion, Priority, Safety, Source, Status, TaskIn

_FENCE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)
_HOURS = re.compile(r"(\d+(?:\.\d+)?)")
_PRIORITIES = {item.value for item in Priority}
_CATEGORIES = {item.value for item in Category}
_CRITERIA = {item.value for item in Criterion}
_SAFETY = {item.value for item in Safety}


class ModelDraftRejected(ValueError):
    """The model text cannot be turned into a draft at all."""


def parse_model_payload(raw: str, tz_name: str, *, excerpt: str | None = None) -> TaskIn:
    data = _load_object(raw)
    needs_review = data.get("needs_review", True)
    if not isinstance(needs_review, bool):
        needs_review = True

    priority_text = str(data.get("priority", "")).lower().strip()
    if priority_text not in _PRIORITIES:
        priority_text = Priority.medium.value
        needs_review = True

    category_text = str(data.get("category", "")).lower().strip()
    if category_text not in _CATEGORIES:
        category_text = Category.uncategorized.value
        needs_review = True

    criterion_text = str(data.get("criterion", "")).lower().strip()
    if criterion_text not in _CRITERIA:
        criterion_text = Criterion.unset.value
        needs_review = True

    safety_text = str(data.get("safety", "")).lower().strip()
    if safety_text not in _SAFETY:
        safety_text = Safety.medium.value
        needs_review = True

    title = data.get("title")
    if not isinstance(title, str) or not " ".join(title.split()):
        raise ModelDraftRejected("model JSON had no title")
    title = " ".join(title.split())[:200]

    due_at, due_was_unreadable = _parse_due(data.get("due_at"), tz_name)
    if due_was_unreadable:
        needs_review = True

    guide = _optional_text(data.get("guide"), 800)
    heading = _optional_text(data.get("guide_heading"), 120)
    hours, hours_unreadable = _parse_hours(data.get("estimate_hours"))
    if hours_unreadable:
        needs_review = True
    attached = bool(excerpt and excerpt.strip())
    if not attached and (guide or heading or hours is not None):
        guide = None
        heading = None
        hours = None
        needs_review = True

    return TaskIn(
        title=title,
        notes=_optional_note(data.get("notes"), 4000),
        status=Status.open,
        priority=Priority(priority_text),
        category=Category(category_text),
        criterion=Criterion(criterion_text),
        safety=Safety(safety_text),
        reason=_optional_text(data.get("reason"), 400),
        location=_optional_text(data.get("location"), 120),
        asset=_optional_asset(data.get("asset")),
        due_at=due_at,
        needs_review=needs_review,
        source=Source.capture,
        guide=guide,
        guide_heading=heading,
        estimate_hours=hours,
    )


def _load_object(raw: str) -> dict:
    text = raw.strip()
    fenced = _FENCE.search(text)
    if fenced:
        text = fenced.group(1).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ModelDraftRejected("model response was not JSON") from exc
    if not isinstance(data, dict):
        raise ModelDraftRejected("model JSON was not an object")
    return data


def _parse_hours(value: object) -> tuple[float | None, bool]:
    if value is None or value == "" or value == "null":
        return None, False
    if isinstance(value, bool):
        return None, True
    if isinstance(value, int | float):
        number = float(value)
    elif isinstance(value, str):
        match = _HOURS.search(value)
        if match is None:
            return None, True
        number = float(match.group(1))
    else:
        return None, True
    if number < 0 or number > 999:
        return None, True
    return number, False


def _optional_note(value: object, limit: int) -> str | None:
    if not isinstance(value, str):
        return None
    lines = [" ".join(line.split()) for line in value.replace("\r\n", "\n").split("\n")]
    text = "\n".join(line for line in lines if line)
    if not text or text.lower() == "null":
        return None
    return text[:limit]


def _optional_text(value: object, limit: int) -> str | None:
    if not isinstance(value, str):
        return None
    text = " ".join(value.split())
    if not text or text.lower() == "null":
        return None
    return text[:limit]


def _optional_asset(value: object) -> str | None:
    text = _optional_text(value, 80)
    if text is None:
        return None
    return text.upper()


def _parse_due(value: object, tz_name: str) -> tuple[datetime | None, bool]:
    """Return `(due, unreadable)`. Null is readable. A bad string is not."""

    if value is None or value == "" or value == "null":
        return None, False
    if not isinstance(value, str):
        return None, True
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None, True
    zone = ZoneInfo(tz_name)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=zone), False
    return parsed.astimezone(zone), False


def parse_summary(raw: str) -> str:
    """One shift paragraph. Ollama is asked for JSON, so the sentence is a field."""

    data = _load_object(raw)
    text = _optional_text(data.get("summary"), 1200)
    if text is None:
        raise ModelDraftRejected("model summary was empty")
    return text
