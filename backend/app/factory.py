"""Application wiring.

HTTP routes stay thin. Task routes call a task service. Capture calls a model
only for a draft, then the supervisor saves through the same task service.
Nothing in the API imports sqlite3.
"""

from dataclasses import dataclass

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import capture, health, tasks
from app.clock import now_at_site
from app.config import Settings
from app.db.repository import TaskRepository
from app.db.seed import seed_board
from app.llm.providers import build_provider
from app.services.capture import CaptureRejected, CaptureService, ModelClient
from app.services.tasks import TaskNotFound, TaskService

_AUTO = object()


@dataclass(frozen=True)
class CaptureStatus:
    provider_name: str
    model: str | None
    mode: str


def create_app(
    settings: Settings | None = None,
    provider: ModelClient | None | object = _AUTO,
) -> FastAPI:
    settings = settings or Settings()
    repo = TaskRepository(settings.resolved_database_path())
    task_service = TaskService(repo, settings.site_timezone)
    if provider is _AUTO:
        resolved, skip_reason = build_provider(settings)
    else:
        resolved = provider
        skip_reason = None if provider is not None else "disabled"
    capture_service = CaptureService(settings.site_timezone, resolved, skip_reason)

    app = FastAPI(
        title="Pitboard",
        summary="Shift task board for an open-pit mine desk.",
        version="0.1.0",
    )
    app.state.settings = settings
    app.state.repo = repo
    app.state.tasks = task_service
    app.state.capture = capture_service
    app.state.capture_status = _capture_status(settings, resolved)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list(),
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(TaskNotFound)
    async def _missing(_request: Request, _exc: TaskNotFound) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": "Task not found"})

    @app.exception_handler(CaptureRejected)
    async def _rejected(_request: Request, exc: CaptureRejected) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": exc.detail})

    app.include_router(health.router, prefix="/api")
    app.include_router(tasks.router, prefix="/api")
    app.include_router(capture.router, prefix="/api")

    # An empty desk is seeded once, with times relative to the site clock,
    # so the first launch is a shift already in progress. Tests turn this off.
    repo.init()
    if settings.seed_on_empty and repo.count() == 0:
        seed_board(task_service, now_at_site(settings.site_timezone))

    return app


def _capture_status(settings: Settings, provider: ModelClient | None) -> CaptureStatus:
    kind = settings.llm_provider.strip().lower()
    if kind not in {"ollama", "openai", "fallback"}:
        kind = "fallback"
    if provider is None:
        return CaptureStatus(provider_name=kind, model=None, mode="rules")
    if kind == "openai":
        return CaptureStatus("openai", settings.openai_model, "model")
    if kind == "ollama":
        return CaptureStatus("ollama", settings.ollama_model, "model")
    return CaptureStatus("stub", None, "model")
