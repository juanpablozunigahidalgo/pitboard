from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter()


class Health(BaseModel):
    status: str
    site_name: str
    site_timezone: str
    llm_provider: str
    llm_model: str | None
    # "model" when a client is configured, "rules" when capture will not call one.
    # This does not probe the model. A dead Ollama still reports "model" until a draft fails.
    capture: str


@router.get("/health", response_model=Health)
def health(request: Request) -> Health:
    settings = request.app.state.settings
    capture_status = request.app.state.llm.health_status()
    return Health(
        status="ok",
        site_name=settings.site_name,
        site_timezone=settings.site_timezone,
        llm_provider=capture_status.provider_name,
        llm_model=capture_status.model,
        capture=capture_status.mode,
    )
