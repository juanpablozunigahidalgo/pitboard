"""Which model the desk is using right now.

The choice lives in this process. A restart goes back to `.env`. The external
key is kept in memory and is never returned by the API.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass

import httpx

from app.config import Settings
from app.llm.providers import OllamaProvider, OpenAICompatibleProvider

_UNSET = object()
_KINDS = {"ollama", "openai", "fallback"}


@dataclass(frozen=True)
class CaptureStatus:
    provider_name: str
    model: str | None
    mode: str


class LlmRuntime:
    def __init__(self, settings: Settings, forced: object = _UNSET) -> None:
        self._settings = settings
        self._timeout = settings.llm_timeout_seconds
        self._lock = threading.Lock()
        self._forced = forced is not _UNSET
        self._forced_provider = None if forced is _UNSET else forced
        kind = _kind(settings.llm_provider)
        self._provider = kind
        self._local_model = settings.ollama_model
        self._local_base_url = settings.ollama_base_url
        self._external_model = settings.openai_model
        self._external_base_url = settings.openai_base_url
        self._api_key = settings.openai_api_key.strip()
        if kind == "ollama":
            self._local_model = settings.ollama_model
        elif kind == "openai":
            self._external_model = settings.openai_model

    def resolve(self) -> tuple[object | None, str | None]:
        with self._lock:
            if self._forced:
                provider = self._forced_provider
                return provider, None if provider is not None else "disabled"
            kind = self._provider
            local_model = self._local_model
            local_base = self._local_base_url
            external_model = self._external_model
            external_base = self._external_base_url
            api_key = self._api_key
            timeout = self._timeout
        if kind == "openai":
            if not api_key:
                return None, "no_key"
            return (
                OpenAICompatibleProvider(
                    base_url=external_base,
                    api_key=api_key,
                    model=external_model,
                    timeout_seconds=timeout,
                ),
                None,
            )
        if kind == "ollama":
            return (
                OllamaProvider(
                    base_url=local_base,
                    model=local_model,
                    timeout_seconds=timeout,
                ),
                None,
            )
        return None, "disabled"

    def configure(
        self,
        *,
        provider: str,
        local_model: str,
        local_base_url: str,
        external_model: str,
        external_base_url: str,
        api_key: str | None,
    ) -> None:
        kind = _kind(provider)
        if kind == "unknown":
            raise ValueError("Choose local, external, or rules.")
        local_model = local_model.strip() or self._settings.ollama_model
        local_base_url = local_base_url.strip() or self._settings.ollama_base_url
        external_model = external_model.strip() or self._settings.openai_model
        external_base_url = external_base_url.strip() or self._settings.openai_base_url
        if kind == "ollama" and not local_model:
            raise ValueError("Choose a local model.")
        if kind == "openai" and not external_model:
            raise ValueError("Choose an external model.")
        if kind == "ollama":
            _check_url(local_base_url)
        if kind == "openai":
            _check_url(external_base_url)
        with self._lock:
            self._provider = kind
            self._local_model = local_model
            self._local_base_url = local_base_url
            self._external_model = external_model
            self._external_base_url = external_base_url
            if api_key is not None and api_key.strip():
                self._api_key = api_key.strip()

    def view(self) -> dict[str, object]:
        provider, _reason = self.resolve()
        with self._lock:
            kind = self._provider if not self._forced else _kind(self._settings.llm_provider)
            local_model = self._local_model
            local_base = self._local_base_url
            external_model = self._external_model
            external_base = self._external_base_url
            key_set = bool(self._api_key)
        if kind == "openai":
            model, base = external_model, external_base
        elif kind == "ollama":
            model, base = local_model, local_base
        else:
            model, base = None, local_base
        return {
            "provider": kind if kind in _KINDS else "fallback",
            "model": model or None,
            "base_url": base,
            "local_model": local_model,
            "local_base_url": local_base,
            "external_model": external_model,
            "external_base_url": external_base,
            "key_set": key_set,
            "capture": "model" if provider is not None else "rules",
        }

    def health_status(self) -> CaptureStatus:
        if self._forced:
            provider, _reason = self.resolve()
            return _status_from_settings(self._settings, provider)
        with self._lock:
            kind = self._provider if self._provider in _KINDS else "fallback"
            local_model = self._local_model
            external_model = self._external_model
            api_key = self._api_key
        if kind == "openai" and not api_key:
            return CaptureStatus("openai", None, "rules")
        if kind != "ollama" and kind != "openai":
            return CaptureStatus("fallback", None, "rules")
        if kind == "openai":
            return CaptureStatus("openai", external_model or None, "model")
        return CaptureStatus("ollama", local_model or None, "model")

    async def local_models(self) -> list[str]:
        with self._lock:
            base_url = self._local_base_url
        return await ollama_model_names(base_url)


def _kind(value: str) -> str:
    cleaned = value.strip().lower()
    if cleaned in _KINDS:
        return cleaned
    return "unknown" if cleaned else "fallback"


def _check_url(value: str) -> None:
    if not value.startswith(("http://", "https://")):
        raise ValueError("The address must start with http:// or https://.")


def _status_from_settings(settings: Settings, provider: object | None) -> CaptureStatus:
    kind = settings.llm_provider.strip().lower()
    if kind not in _KINDS:
        kind = "fallback"
    if provider is None:
        return CaptureStatus(kind, None, "rules")
    if kind == "openai":
        return CaptureStatus("openai", settings.openai_model, "model")
    if kind == "ollama":
        return CaptureStatus("ollama", settings.ollama_model, "model")
    return CaptureStatus("stub", None, "model")


async def ollama_model_names(base_url: str) -> list[str]:
    """Names from a local Ollama. An unreachable host is an empty list."""

    url = base_url.rstrip("/") + "/api/tags"
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            body = response.json()
    except (httpx.HTTPError, ValueError):
        return []
    models = body.get("models") if isinstance(body, dict) else None
    if not isinstance(models, list):
        return []
    names: list[str] = []
    for item in models:
        if isinstance(item, dict) and isinstance(item.get("name"), str):
            names.append(item["name"])
    return names
