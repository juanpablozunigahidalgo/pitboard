"""One paragraph about the duties in view. Nothing is saved."""

import logging
from collections.abc import Callable
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.clock import now_at_site
from app.domain.models import Priority, Status, Task
from app.llm.parsing import parse_summary
from app.llm.runtime import LlmRuntime
from app.services.tasks import TaskService

logger = logging.getLogger("uvicorn.error")


def _system(instruction: str) -> str:
    rule = instruction.strip()[:4000]
    return (
        "You write one short paragraph for a mine maintenance supervisor. "
        'Reply with JSON only: {"summary": "..."}. '
        "Use only the duties in the list. Do not invent machines, work, or times. "
        "Name overdue and critical items first. Do not tell anyone to close a task.\n\n"
        f"Site instruction:\n{rule}"
    )


_WARNINGS = {
    "disabled": "Language model is off. This summary used the on-site counts.",
    "no_key": "No model API key is set. This summary used the on-site counts.",
    "error": (
        "The model did not return a usable summary. This summary used the on-site counts."
    ),
}


class ShiftSummary(BaseModel):
    text: str
    interpreter: Literal["llm", "fallback"]
    warning: str | None = None


class SummaryService:
    def __init__(
        self,
        tasks: TaskService,
        runtime: LlmRuntime,
        tz_name: str,
        instruction: Callable[[], str],
    ) -> None:
        self.tasks = tasks
        self.runtime = runtime
        self.tz_name = tz_name
        self.instruction = instruction

    async def summarise(self, status: Status | None) -> ShiftSummary:
        chosen = self.tasks.list_tasks(status)
        moment = now_at_site(self.tz_name)
        provider, reason = self.runtime.resolve()
        if provider is not None:
            try:
                raw = await provider.complete(
                    _system(self.instruction()),
                    _duty_list(chosen, moment),
                )
                return ShiftSummary(text=parse_summary(raw), interpreter="llm", warning=None)
            except Exception as exc:
                logger.info("summary fell back: %s", type(exc).__name__)
                reason = "error"
        return ShiftSummary(
            text=rules_summary(chosen, moment),
            interpreter="fallback",
            warning=_WARNINGS[reason or "disabled"],
        )


def rules_summary(tasks: list[Task], now: datetime) -> str:
    if not tasks:
        return "No duties in this view."
    open_tasks = [task for task in tasks if task.status == Status.open]
    if not open_tasks:
        count = len(tasks)
        word = "duty is" if count == 1 else "duties are"
        return f"{count} {word} closed. Nothing in this view is still open."

    groups: dict[str, list[Task]] = {}
    for task in open_tasks:
        groups.setdefault(task.asset or "no machine", []).append(task)
    overdue = [
        task
        for task in open_tasks
        if task.due_at is not None and task.due_at < now
    ]
    critical = [task for task in open_tasks if task.priority == Priority.critical]
    duty = "duty" if len(open_tasks) == 1 else "duties"
    machine = "machine" if len(groups) == 1 else "machines"
    sentences = [f"{len(open_tasks)} open {duty} across {len(groups)} {machine}."]
    if overdue:
        sentences.append(f"{len(overdue)} overdue, including {_where(overdue[0])}.")
    elif critical:
        sentences.append(f"{len(critical)} critical, including {_where(critical[0])}.")
    else:
        asset, duties = max(groups.items(), key=lambda item: len(item[1]))
        sentences.append(f"{asset} has {len(duties)}.")
    return " ".join(sentences)


def _where(task: Task) -> str:
    if task.asset:
        return f"{task.title} on {task.asset}"
    return task.title


def _duty_list(tasks: list[Task], now: datetime) -> str:
    lines: list[str] = []
    for task in tasks[:40]:
        due = task.due_at.isoformat(timespec="minutes") if task.due_at else "no due time"
        late = ""
        if task.status == Status.open and task.due_at is not None and task.due_at < now:
            late = " overdue"
        asset = task.asset or "no machine"
        lines.append(
            f"- [{task.status}] {asset}: {task.title} | "
            f"{task.priority} | {task.category} | {due}{late}"
        )
    clock = now.isoformat(timespec="minutes")
    body = "\n".join(lines) if lines else "(none)"
    return f"Site time: {clock}\nDuties:\n{body}"
