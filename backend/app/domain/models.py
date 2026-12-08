"""Task shape for one shift desk.

Categories match how a mine supervisor already sorts work: safety,
maintenance, production, environment, compliance. `uncategorized` means
nobody — including the model — has classified it yet.
"""

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Status(StrEnum):
    open = "open"
    done = "done"


class Priority(StrEnum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class Category(StrEnum):
    safety = "safety"
    maintenance = "maintenance"
    production = "production"
    environment = "environment"
    compliance = "compliance"
    uncategorized = "uncategorized"


class Safety(StrEnum):
    """How soon someone can get hurt."""

    live_risk = "live_risk"
    high = "high"
    medium = "medium"
    low = "low"


class Criterion(StrEnum):
    """Which line of the site rule set the priority."""

    safety = "safety"
    environment = "environment"
    production = "production"
    cost = "cost"
    unset = "unset"


class Source(StrEnum):
    manual = "manual"
    capture = "capture"


def _collapsed(value: str) -> str:
    return " ".join(value.split())


def _kept_lines(value: str) -> str:
    lines = [" ".join(line.split()) for line in value.replace("\r\n", "\n").split("\n")]
    return "\n".join(line for line in lines if line)


class TaskIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=4000)
    status: Status = Status.open
    priority: Priority = Priority.medium
    category: Category = Category.uncategorized
    location: str | None = Field(default=None, max_length=120)
    asset: str | None = Field(default=None, max_length=80)
    due_at: datetime | None = None
    needs_review: bool = False
    source: Source = Source.manual
    criterion: Criterion = Criterion.unset
    safety: Safety = Safety.medium
    reason: str | None = Field(default=None, max_length=400)
    guide: str | None = Field(default=None, max_length=800)
    guide_heading: str | None = Field(default=None, max_length=120)
    estimate_hours: float | None = Field(default=None, ge=0, le=999)

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, value: str) -> str:
        cleaned = _collapsed(value)
        if not cleaned:
            raise ValueError("title is required")
        return cleaned

    @field_validator("notes", mode="before")
    @classmethod
    def notes_keep_lines(cls, value: object) -> object:
        if isinstance(value, str):
            text = _kept_lines(value)
            return text or None
        return value

    @field_validator(
        "location", "asset", "reason", "guide", "guide_heading", mode="before"
    )
    @classmethod
    def blank_to_none(cls, value: object) -> object:
        if isinstance(value, str):
            text = _collapsed(value)
            return text or None
        return value

    @field_validator("estimate_hours", mode="before")
    @classmethod
    def blank_hours(cls, value: object) -> object:
        if value == "" or value == "null":
            return None
        return value


class TaskPatch(BaseModel):
    """Partial update. Omitted fields stay as they are. JSON null clears them."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, max_length=200)
    notes: str | None = Field(default=None, max_length=4000)
    status: Status | None = None
    priority: Priority | None = None
    category: Category | None = None
    location: str | None = Field(default=None, max_length=120)
    asset: str | None = Field(default=None, max_length=80)
    due_at: datetime | None = None
    needs_review: bool | None = None
    criterion: Criterion | None = None
    safety: Safety | None = None
    reason: str | None = Field(default=None, max_length=400)
    guide: str | None = Field(default=None, max_length=800)
    guide_heading: str | None = Field(default=None, max_length=120)
    estimate_hours: float | None = Field(default=None, ge=0, le=999)

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = _collapsed(value)
        if not cleaned:
            raise ValueError("title is required")
        return cleaned

    @field_validator("notes", mode="before")
    @classmethod
    def notes_keep_lines(cls, value: object) -> object:
        if isinstance(value, str):
            text = _kept_lines(value)
            return text or None
        return value

    @field_validator(
        "location", "asset", "reason", "guide", "guide_heading", mode="before"
    )
    @classmethod
    def blank_to_none(cls, value: object) -> object:
        if isinstance(value, str):
            text = _collapsed(value)
            return text or None
        return value

    @field_validator("estimate_hours", mode="before")
    @classmethod
    def blank_hours(cls, value: object) -> object:
        if value == "" or value == "null":
            return None
        return value


class Task(BaseModel):
    id: str
    title: str
    notes: str | None
    status: Status
    priority: Priority
    category: Category
    location: str | None
    asset: str | None
    due_at: datetime | None
    needs_review: bool
    source: Source
    criterion: Criterion = Criterion.unset
    safety: Safety = Safety.medium
    reason: str | None = None
    guide: str | None = None
    guide_heading: str | None = None
    estimate_hours: float | None = None
    created_at: datetime
    updated_at: datetime
