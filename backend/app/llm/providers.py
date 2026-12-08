"""Model clients.

Both clients only return text. Turning that text into a task is the parser's
job, so a chatty or broken response cannot write to the database from here.
"""

import logging
from dataclasses import dataclass

import httpx

from app.config import Settings

logger = logging.getLogger("pitboard.llm")


class LlmError(Exception):
    """The model did not return usable text."""


@dataclass(frozen=True)
class OllamaProvider:
    """Local Ollama. Free, on this machine, no API key."""

    base_url: str
    model: str
    timeout_seconds: float

    async def complete(self, system: str, user: str) -> str:
        payload = {
            "model": self.model,
            "stream": False,
            "format": "json",
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "options": {"temperature": 0.1},
        }
        return await _post_for_text(
            url=self.base_url.rstrip("/") + "/api/chat",
            payload=payload,
            headers={},
            timeout=self.timeout_seconds,
            path=("message", "content"),
        )


@dataclass(frozen=True)
class OpenAICompatibleProvider:
    """Any host that speaks the OpenAI chat-completions API."""

    base_url: str
    api_key: str
    model: str
    timeout_seconds: float

    async def complete(self, system: str, user: str) -> str:
        url = self.base_url.rstrip("/") + "/chat/completions"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        payload = {
            "model": self.model,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
            "messages": messages,
        }
        try:
            return await _post_for_text(
                url=url,
                payload=payload,
                headers=headers,
                timeout=self.timeout_seconds,
                path=("choices", 0, "message", "content"),
            )
        except LlmError:
            # Gemini and some free hosts reject or ignore response_format.
            plain = {
                "model": self.model,
                "temperature": 0.1,
                "messages": messages,
            }
            return await _post_for_text(
                url=url,
                payload=plain,
                headers=headers,
                timeout=self.timeout_seconds,
                path=("choices", 0, "message", "content"),
            )


def build_provider(
    settings: Settings,
) -> tuple[OllamaProvider | OpenAICompatibleProvider | None, str | None]:
    """Return a client, or `(None, reason)` when capture should stay on rules.

    Reasons are `disabled` (explicit fallback or unknown provider) and `no_key`.
    """

    kind = settings.llm_provider.strip().lower()
    timeout = settings.llm_timeout_seconds
    if kind == "openai":
        if not settings.openai_api_key.strip():
            return None, "no_key"
        return (
            OpenAICompatibleProvider(
                base_url=settings.openai_base_url,
                api_key=settings.openai_api_key,
                model=settings.openai_model,
                timeout_seconds=timeout,
            ),
            None,
        )
    if kind == "ollama":
        return (
            OllamaProvider(
                base_url=settings.ollama_base_url,
                model=settings.ollama_model,
                timeout_seconds=timeout,
            ),
            None,
        )
    if kind != "fallback":
        logger.warning("Unknown LLM_PROVIDER %r; using the rules fallback", settings.llm_provider)
    return None, "disabled"


async def _post_for_text(
    *,
    url: str,
    payload: dict,
    headers: dict[str, str],
    timeout: float,
    path: tuple[str | int, ...],
) -> str:
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload, headers=headers)
            if response.status_code >= 400:
                detail = (response.text or "")[:240]
                logger.info("llm http %s: %s", response.status_code, detail)
                raise LlmError(f"HTTP{response.status_code}")
            body = response.json()
            content = _dig(body, path)
    except LlmError:
        raise
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise LlmError(type(exc).__name__) from exc
    if not isinstance(content, str) or not content.strip():
        raise LlmError("empty model response")
    return content


def _dig(body: object, path: tuple[str | int, ...]) -> object:
    current = body
    for step in path:
        if isinstance(step, int):
            if not isinstance(current, list):
                raise TypeError("expected a list in the model response")
            current = current[step]
        else:
            if not isinstance(current, dict):
                raise TypeError("expected an object in the model response")
            current = current[step]
    return current
