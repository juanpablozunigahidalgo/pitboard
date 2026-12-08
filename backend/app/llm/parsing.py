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

from app.domain.models import Category, Priority, Source, Status, TaskIn

_FENCE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)
_PRIORITIES = {item.value for item in Priority}
_CATEGORIES = {item.value for item in Category}


class ModelDraftRejected(ValueError):
    """The model text cannot be turned into a draft at all."""


def parse_model_payload(raw: str, tz_name: str) -> TaskIn:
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

    title = data.get("title")
    if not isinstance(title, str) or not " ".join(title.split()):
        raise ModelDraftRejected("model JSON had no title")
    title = " ".join(title.split())[:200]

    due_at, due_was_unreadable = _parse_due(data.get("due_at"), tz_name)
    if due_was_unreadable:
        needs_review = True

    return TaskIn(
        title=title,
        notes=_optional_text(data.get("notes"), 4000),
        status=Status.open,
        priority=Priority(priority_text),
        category=Category(category_text),
        location=_optional_text(data.get("location"), 120),
        asset=_optional_asset(data.get("asset")),
        due_at=due_at,
        needs_review=needs_review,
        source=Source.capture,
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
