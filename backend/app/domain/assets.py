"""Fleet units the radio desk can recognise.

Every unit shares the same JSON shape. Specs use one schema so haul trucks,
shovels, drills, graders, and water carts all store the same fields — unused
numbers stay null.
"""

from __future__ import annotations

import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

# Open pit site number: OP + year manufactured + 4-digit internal serial.
# Example: OP20203344
EQUIPMENT_NUMBER = re.compile(r"^OP\d{8}$", re.IGNORECASE)


def _collapsed(value: str) -> str:
    return " ".join(value.split())


class AssetSpecs(BaseModel):
    """Technical sheet shared by every fleet kind."""

    model_config = ConfigDict(extra="forbid")

    year_manufactured: int | None = Field(default=None, ge=1970, le=2100)
    payload_tonnes: float | None = Field(default=None, ge=0, le=10000)
    bucket_m3: float | None = Field(default=None, ge=0, le=1000)
    gross_power_kw: float | None = Field(default=None, ge=0, le=20000)
    empty_weight_kg: float | None = Field(default=None, ge=0, le=2_000_000)
    max_speed_kmh: float | None = Field(default=None, ge=0, le=200)
    fuel: str | None = Field(default=None, max_length=40)
    drive: str | None = Field(default=None, max_length=40)
    tire_or_undercarriage: str | None = Field(default=None, max_length=80)
    notes: str | None = Field(default=None, max_length=400)

    @field_validator("fuel", "drive", "tire_or_undercarriage", "notes", mode="before")
    @classmethod
    def blank_to_none(cls, value: object) -> object:
        if isinstance(value, str):
            text = _collapsed(value)
            return text or None
        return value


class Asset(BaseModel):
    id: str
    model_name: str
    kind: str
    manufacturer: str
    description: str | None = None
    specs: AssetSpecs = Field(default_factory=AssetSpecs)


class AssetIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=40)
    model_name: str = Field(min_length=1, max_length=80)
    kind: str = Field(min_length=1, max_length=80)
    manufacturer: str = Field(min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=400)
    specs: AssetSpecs = Field(default_factory=AssetSpecs)

    @field_validator("id", mode="before")
    @classmethod
    def equipment_number(cls, value: object) -> object:
        if isinstance(value, str):
            text = _collapsed(value).upper().replace(" ", "").replace("-", "")
            if not text:
                raise ValueError("required")
            if not EQUIPMENT_NUMBER.match(text):
                raise ValueError(
                    "Equipment number must be OP + year + 4 digits, e.g. OP20203344"
                )
            return text
        return value

    @field_validator("model_name", "kind", "manufacturer", mode="before")
    @classmethod
    def required_text(cls, value: object) -> object:
        if isinstance(value, str):
            text = _collapsed(value)
            if not text:
                raise ValueError("required")
            return text
        return value

    @field_validator("description", mode="before")
    @classmethod
    def blank_description(cls, value: object) -> object:
        if isinstance(value, str):
            text = _collapsed(value)
            return text or None
        return value


class AssetPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model_name: str | None = Field(default=None, max_length=80)
    kind: str | None = Field(default=None, max_length=80)
    manufacturer: str | None = Field(default=None, max_length=80)
    description: str | None = Field(default=None, max_length=400)
    specs: AssetSpecs | None = None

    @field_validator("model_name", "kind", "manufacturer", mode="before")
    @classmethod
    def collapse_optional(cls, value: object) -> object:
        if isinstance(value, str):
            text = _collapsed(value)
            return text or None
        return value

    @field_validator("description", mode="before")
    @classmethod
    def blank_description(cls, value: object) -> object:
        if isinstance(value, str):
            text = _collapsed(value)
            return text or None
        return value
