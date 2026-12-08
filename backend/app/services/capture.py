"""Plain language in, a reviewable draft out.

Nothing is stored here. The supervisor accepts the draft through the normal
task API, which is the same path as typing a task by hand.
"""

import logging
from collections.abc import Callable
from datetime import datetime
from typing import Literal, Protocol

from pydantic import BaseModel, Field

from app.clock import now_at_site
from app.domain.models import TaskIn
from app.llm.fallback import rules_capture, structured_report
from app.llm.parsing import parse_model_payload
from app.llm.prompt import system_prompt, user_prompt
from app.llm.runtime import LlmRuntime

# uvicorn.error is already on the console, so a fallback is visible in the demo terminal.
logger = logging.getLogger("uvicorn.error")

_WARNINGS = {
    "disabled": ("Language model is off. This draft used the on-site rules — please review it."),
    "no_key": ("No model API key is set. This draft used the on-site rules — please review it."),
    "error": (
        "The model did not return a usable draft. "
        "This draft used the on-site rules — please review it."
    ),
}


class ModelClient(Protocol):
    async def complete(self, system: str, user: str) -> str: ...


class CaptureRejected(Exception):
    def __init__(self, detail: str) -> None:
        self.detail = detail
        super().__init__(detail)


class CaptureDraft(BaseModel):
    draft: TaskIn
    interpreter: Literal["llm", "fallback"]
    warning: str | None = None


class CaptureText(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    excerpt: str | None = Field(default=None, max_length=4000)


class CaptureService:
    def __init__(self, tz_name: str, runtime: LlmRuntime, instruction: Callable[[], str]) -> None:
        self.tz_name = tz_name
        self.runtime = runtime
        self.instruction = instruction

    async def draft(
        self,
        text: str,
        excerpt: str | None = None,
        *,
        now: datetime | None = None,
    ) -> CaptureDraft:
        cleaned = " ".join(text.split())
        if not cleaned:
            raise CaptureRejected("Write a note before drafting a task.")
        if len(cleaned) > 2000:
            raise CaptureRejected("That note is too long. Keep it under 2000 characters.")
        reference = (excerpt or "").strip() or None
        if reference is not None and len(reference) > 4000:
            raise CaptureRejected("That excerpt is too long. Keep it under 4000 characters.")

        moment = now or now_at_site(self.tz_name)
        provider, skip_reason = self.runtime.resolve()
        if provider is not None:
            try:
                raw = await provider.complete(
                    system_prompt(moment, self.tz_name, self.instruction()),
                    user_prompt(cleaned, reference),
                )
                incoming = parse_model_payload(raw, self.tz_name, excerpt=reference)
                incoming = _keep_source_words(incoming, cleaned)
                return CaptureDraft(draft=incoming, interpreter="llm", warning=None)
            except Exception as exc:
                # A down model, a timeout, or junk JSON must not stop the shift.
                logger.info("capture fell back: %s: %s", type(exc).__name__, exc)
                reason = "error"
                detail = str(exc).strip()
                rules = rules_capture(cleaned, moment, reference)
                warning = _WARNINGS[reason]
                if detail and len(detail) < 80:
                    warning = f"{warning} ({detail})"
                return CaptureDraft(draft=rules, interpreter="fallback", warning=warning)
        else:
            reason = skip_reason or "disabled"

        return CaptureDraft(
            draft=rules_capture(cleaned, moment, reference),
            interpreter="fallback",
            warning=_WARNINGS[reason],
        )


def _keep_source_words(incoming: TaskIn, original: str) -> TaskIn:
    """Keep the radio note on the draft when the model leaves notes empty."""

    if incoming.notes:
        return incoming
    report = structured_report(original, incoming.asset)
    return incoming.model_copy(update={"notes": report})
