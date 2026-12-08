"""Radio interview: voice/text in, short questions, then a duty.

Keeps sessions in process memory. Max two clarifying questions, then a draft.
Risk language defaults to must-attend-now and live risk.

Unit matching uses the fleet register: OP numbers, model nicknames, manufacturer
names (Caterpillar / Cat), and kind. Ambiguous hits ask for the company number
and give short clues.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field

from pydantic import BaseModel, Field

from app.domain.assets import Asset
from app.domain.models import Criterion, Priority, Safety, TaskIn
from app.services.assets import AssetService
from app.services.capture import CaptureService
from app.services.tasks import TaskService

_MAX_ASKS = 2
_RISK = re.compile(
    r"\b(?:kill|killed|death|explod|blast|fire|brakes?|steering|chock|isolation|"
    r"lockout|safety[-\s]?critical|hurt|injur|live\s+risk|asap|urgent)\b",
    re.IGNORECASE,
)
_TIME = re.compile(
    r"\b(?:now|asap|urgent|before\s+\d|tomorrow|\d{1,2}\s*(?:am|pm)|"
    r"\d{1,2}:\d{2}|tonight|morning|shift)\b",
    re.IGNORECASE,
)
_MAKER_ALIASES = {
    "CATERPILLAR": ("CATERPILLAR", "CAT", "CAT."),
    "KOMATSU": ("KOMATSU",),
    "HITACHI": ("HITACHI",),
    "LIEBHERR": ("LIEBHERR",),
}


class RadioStart(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    review: bool = True


class RadioReply(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class RadioTurn(BaseModel):
    role: str
    text: str


class RadioResult(BaseModel):
    session_id: str
    status: str
    review: bool
    turns: list[RadioTurn]
    question: str | None = None
    draft: TaskIn | None = None
    task_id: str | None = None
    warning: str | None = None
    interpreter: str | None = None


@dataclass
class _Session:
    id: str
    review: bool
    turns: list[RadioTurn] = field(default_factory=list)
    asks: int = 0
    pending: str | None = None
    bundle: str = ""
    draft: TaskIn | None = None
    task_id: str | None = None
    warning: str | None = None
    interpreter: str | None = None
    candidates: list[str] = field(default_factory=list)


class RadioService:
    def __init__(
        self,
        *,
        assets: AssetService,
        capture: CaptureService,
        tasks: TaskService,
    ) -> None:
        self.assets = assets
        self.capture = capture
        self.tasks = tasks
        self._sessions: dict[str, _Session] = {}

    async def start(self, body: RadioStart) -> RadioResult:
        text = " ".join(body.text.split())
        session = _Session(id=str(uuid.uuid4()), review=body.review)
        session.turns.append(RadioTurn(role="operator", text=text))
        session.bundle = text
        self._sessions[session.id] = session
        return await self._advance(session)

    async def reply(self, session_id: str, body: RadioReply) -> RadioResult:
        session = self._sessions.get(session_id)
        if session is None:
            raise KeyError(session_id)
        text = " ".join(body.text.split())
        session.turns.append(RadioTurn(role="operator", text=text))
        if session.pending == "asset":
            session.bundle = f"{session.bundle}. Machine {text}"
        elif session.pending == "time":
            session.bundle = f"{session.bundle}. Due {text}"
        else:
            session.bundle = f"{session.bundle}. {text}"
        session.pending = None
        return await self._advance(session)

    async def _advance(self, session: _Session) -> RadioResult:
        fleet = self.assets.list_assets()
        hit = find_units(session.bundle, fleet, prefer_ids=session.candidates)
        risk = bool(_RISK.search(session.bundle))
        has_time = bool(_TIME.search(session.bundle))

        if hit.kind != "exact" and fleet and session.asks < _MAX_ASKS:
            question = unit_question(hit, fleet)
            session.asks += 1
            session.pending = "asset"
            session.candidates = [unit.id for unit in hit.units]
            session.turns.append(RadioTurn(role="desk", text=question))
            return self._result(session, status="asking", question=question)

        asset = hit.units[0] if hit.kind == "exact" and hit.units else None

        if not has_time and not risk and session.asks < _MAX_ASKS:
            question = "When does this need to be attended? Say a time, or say now."
            session.asks += 1
            session.pending = "time"
            session.turns.append(RadioTurn(role="desk", text=question))
            return self._result(session, status="asking", question=question)

        capture = await self.capture.draft(session.bundle)
        draft = capture.draft
        updates: dict = {}
        if asset is not None:
            updates["asset"] = asset.id
        elif hit.units and not draft.asset:
            # Best guess after asks exhausted — still stamp the top candidate.
            updates["asset"] = hit.units[0].id
        if risk or draft.safety == Safety.live_risk:
            updates.update(
                {
                    "priority": Priority.critical,
                    "safety": Safety.live_risk,
                    "criterion": Criterion.safety
                    if draft.criterion == Criterion.unset
                    else draft.criterion,
                    "reason": draft.reason or "Called as a live risk. Attend now.",
                }
            )
        if updates:
            draft = draft.model_copy(update=updates)

        session.draft = draft
        session.warning = capture.warning
        session.interpreter = capture.interpreter
        session.turns.append(
            RadioTurn(
                role="desk",
                text="Duty ready." if session.review else "Duty filed on the board.",
            )
        )

        if not session.review:
            saved = self.tasks.create(draft)
            session.task_id = saved.id
            return self._result(session, status="saved")

        return self._result(session, status="ready")

    def _result(
        self,
        session: _Session,
        *,
        status: str,
        question: str | None = None,
    ) -> RadioResult:
        return RadioResult(
            session_id=session.id,
            status=status,
            review=session.review,
            turns=list(session.turns),
            question=question,
            draft=session.draft,
            task_id=session.task_id,
            warning=session.warning,
            interpreter=session.interpreter,
        )


class RadioNotFound(Exception):
    pass


@dataclass
class UnitHit:
    kind: str  # exact | candidates | none
    units: list[Asset]
    clue: str = ""


def find_units(
    text: str,
    fleet: list[Asset],
    *,
    prefer_ids: list[str] | None = None,
) -> UnitHit:
    if not fleet:
        return UnitHit(kind="none", units=[])

    spaced = text.upper()
    compact = spaced.replace("-", "").replace(" ", "")
    scope = fleet
    if prefer_ids:
        preferred = [unit for unit in fleet if unit.id in prefer_ids]
        if preferred:
            scope = preferred

    # 1) Full company number OP20203344.
    for unit in sorted(scope, key=lambda item: len(item.id), reverse=True):
        code = unit.id.upper()
        if code in compact or code in spaced.replace(" ", ""):
            return UnitHit(kind="exact", units=[unit], clue="equipment number")

    # 2) Last four digits of the serial, if unique in scope.
    serial_hits: list[Asset] = []
    for unit in scope:
        serial = unit.id[-4:]
        if re.search(rf"\b{re.escape(serial)}\b", spaced):
            serial_hits.append(unit)
    if len(serial_hits) == 1:
        return UnitHit(kind="exact", units=serial_hits, clue="serial")
    if len(serial_hits) > 1:
        return UnitHit(kind="candidates", units=serial_hits, clue="serial")

    # 3) Full model name or nickname (793F, 930E-5, EX3600…).
    model_hits = _match_models(spaced, scope)
    if len(model_hits) == 1:
        return UnitHit(kind="exact", units=model_hits, clue="model")
    if len(model_hits) > 1:
        return UnitHit(kind="candidates", units=model_hits, clue="model")

    # 4) Manufacturer ("Caterpillar" / "Cat") optionally narrowed by kind ("truck").
    maker_hits = _match_makers(spaced, scope)
    kind_hits = _match_kinds(spaced, scope)
    if maker_hits and kind_hits:
        narrowed = [unit for unit in maker_hits if unit.id in {item.id for item in kind_hits}]
        if len(narrowed) == 1:
            return UnitHit(kind="exact", units=narrowed, clue="manufacturer")
        if len(narrowed) > 1:
            return UnitHit(kind="candidates", units=narrowed, clue="manufacturer")
    if len(maker_hits) == 1:
        return UnitHit(kind="exact", units=maker_hits, clue="manufacturer")
    if len(maker_hits) > 1:
        return UnitHit(kind="candidates", units=maker_hits, clue="manufacturer")

    # 5) Kind alone: haul truck, shovel, drill…
    if len(kind_hits) == 1:
        return UnitHit(kind="exact", units=kind_hits, clue="kind")
    if len(kind_hits) > 1:
        return UnitHit(kind="candidates", units=kind_hits, clue="kind")

    return UnitHit(kind="none", units=[])


def unit_question(hit: UnitHit, fleet: list[Asset]) -> str:
    if hit.kind == "candidates" and hit.units:
        lines = [_clue_line(unit) for unit in hit.units[:5]]
        joined = "; ".join(lines)
        if hit.clue == "manufacturer":
            models = sorted({unit.model_name for unit in hit.units})
            model_bit = ", ".join(models[:3])
            return (
                f"Sounds like {hit.units[0].manufacturer}"
                f"{f' — possible models: {model_bit}' if model_bit else ''}. "
                f"Which company number (OP…)? {joined}."
            )
        if hit.clue == "model":
            return (
                f"I hear {hit.units[0].model_name}. "
                f"Which unit number on site? {joined}."
            )
        if hit.clue == "kind":
            return (
                f"More than one {hit.units[0].kind.lower()} on the board. "
                f"Give the OP number: {joined}."
            )
        return f"Which unit? Give the OP number: {joined}."

    sample = fleet[:5]
    lines = [_clue_line(unit) for unit in sample]
    return (
        "Which unit? Say the company number (OP + year + serial), "
        f"or the model. On this desk: {'; '.join(lines)}."
    )


def _clue_line(unit: Asset) -> str:
    where = (unit.description or unit.kind).rstrip(".")
    if len(where) > 42:
        where = where[:40] + "…"
    return f"{unit.id} ({unit.model_name}, {where})"


def _match_models(spaced: str, fleet: list[Asset]) -> list[Asset]:
    hits: list[Asset] = []
    seen: set[str] = set()
    for unit in fleet:
        model = unit.model_name.upper()
        nick = re.sub(r"^(CAT|KOMATSU|HITACHI|LIEBHERR)\s+", "", model)
        nick = nick.split()[0] if nick else ""
        short = re.split(r"[-/]", nick)[0] if nick else ""
        matched = False
        if model in spaced:
            matched = True
        elif nick and re.search(rf"\b{re.escape(nick)}\b", spaced):
            matched = True
        elif len(short) >= 3 and re.search(rf"\b{re.escape(short)}\b", spaced):
            matched = True
        if matched and unit.id not in seen:
            seen.add(unit.id)
            hits.append(unit)
    return hits


def _match_makers(spaced: str, fleet: list[Asset]) -> list[Asset]:
    spoken: set[str] = set()
    for maker, aliases in _MAKER_ALIASES.items():
        for alias in aliases:
            if re.search(rf"\b{re.escape(alias)}\b", spaced):
                spoken.add(maker)
    if not spoken:
        return []
    hits: list[Asset] = []
    for unit in fleet:
        maker = unit.manufacturer.upper()
        if maker in spoken or any(alias in maker for alias in spoken):
            hits.append(unit)
        elif "CAT" in spoken and maker.startswith("CAT"):
            hits.append(unit)
    return hits


def _match_kinds(spaced: str, fleet: list[Asset]) -> list[Asset]:
    # Spoken word → substring that must appear in unit.kind.
    triggers = (
        ("HAUL TRUCK", "HAUL"),
        ("WATER CART", "WATER"),
        ("EXCAVATOR", "EXCAVATOR"),
        ("SHOVEL", "SHOVEL"),
        ("GRADER", "GRADER"),
        ("DRILL", "DRILL"),
        ("TRUCK", "HAUL"),
    )
    wanted: set[str] = set()
    for phrase, token in triggers:
        if re.search(rf"\b{re.escape(phrase)}\b", spaced):
            wanted.add(token)
    if not wanted:
        return []
    return [
        unit
        for unit in fleet
        if any(token in unit.kind.upper() for token in wanted)
    ]
