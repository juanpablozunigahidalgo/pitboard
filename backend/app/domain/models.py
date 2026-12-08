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


class Source(StrEnum):
    manual = "manual"
    capture = "capture"


def _collapsed(value: str) -> str:
    return " ".join(value.split())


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

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, value: str) -> str:
        cleaned = _collapsed(value)
        if not cleaned:
            raise ValueError("title is required")
        return cleaned

    @field_validator("notes", "location", "asset", mode="before")
    @classmethod
    def blank_to_none(cls, value: object) -> object:
        if isinstance(value, str):
            text = _collapsed(value)
            return text or None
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

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = _collapsed(value)
        if not cleaned:
            raise ValueError("title is required")
        return cleaned

    @field_validator("notes", "location", "asset", mode="before")
    @classmethod
    def blank_to_none(cls, value: object) -> object:
        if isinstance(value, str):
            text = _collapsed(value)
            return text or None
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
    created_at: datetime
    updated_at: datetime
