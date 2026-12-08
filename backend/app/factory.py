"""Application wiring.

HTTP routes stay thin. Task routes call a task service. Capture calls a model
only for a draft, then the supervisor saves through the same task service.
Nothing in the API imports sqlite3.
"""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import assets, capture, health, instruction, llm, radio, summary, tasks
from app.clock import now_at_site
from app.config import Settings
from app.db.asset_remap import remap_legacy_task_assets
from app.db.fleet_seed import ensure_op_fleet
from app.db.repository import TaskRepository
from app.db.seed import seed_board
from app.llm.runtime import LlmRuntime
from app.services.assets import AssetService
from app.services.capture import CaptureRejected, CaptureService, ModelClient
from app.services.radio import RadioService
from app.services.summary import SummaryService
from app.services.tasks import TaskNotFound, TaskService

_AUTO = object()


def create_app(
    settings: Settings | None = None,
    provider: ModelClient | None | object = _AUTO,
) -> FastAPI:
    settings = settings or Settings()
    repo = TaskRepository.open(settings)
    task_service = TaskService(repo, settings.site_timezone)
    if provider is _AUTO:
        runtime = LlmRuntime(settings)
    else:
        # Tests pass a stub. It stays in force even if the desk settings change.
        runtime = LlmRuntime(settings, forced=provider)
    capture_service = CaptureService(settings.site_timezone, runtime, repo.get_instruction)
    summary_service = SummaryService(
        task_service,
        runtime,
        settings.site_timezone,
        repo.get_instruction,
    )
    asset_service = AssetService(repo)
    radio_service = RadioService(
        assets=asset_service,
        capture=capture_service,
        tasks=task_service,
    )

    app = FastAPI(
        title="Pitboard",
        summary="Shift task board for an open-pit mine desk.",
        version="0.1.0",
    )
    app.state.settings = settings
    app.state.repo = repo
    app.state.tasks = task_service
    app.state.llm = runtime
    app.state.capture = capture_service
    app.state.summary = summary_service
    app.state.assets = asset_service
    app.state.radio = radio_service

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

    assets.register_asset_errors(app)
    radio.register_radio_errors(app)

    app.include_router(health.router, prefix="/api")
    app.include_router(tasks.router, prefix="/api")
    app.include_router(capture.router, prefix="/api")
    app.include_router(instruction.router, prefix="/api")
    app.include_router(llm.router, prefix="/api")
    app.include_router(summary.router, prefix="/api")
    app.include_router(assets.router, prefix="/api")
    app.include_router(radio.router, prefix="/api")

    # An empty desk is seeded once, with times relative to the site clock,
    # so the first launch is a shift already in progress. Tests turn this off.
    repo.init()
    if settings.seed_on_empty and repo.count() == 0:
        seed_board(task_service, now_at_site(settings.site_timezone))
    if settings.seed_on_empty:
        ensure_op_fleet(asset_service)
        remap_legacy_task_assets(repo, asset_service.list_assets())

    _mount_desk(app, settings.static_dir)
    return app


def _mount_desk(app: FastAPI, static_dir: str) -> None:
    root = Path(static_dir) if static_dir.strip() else None
    if root is None or not root.is_dir():
        return
    assets = root / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    @app.get("/")
    async def spa_index() -> FileResponse:
        return FileResponse(root / "index.html")

    @app.get("/{full_path:path}")
    async def spa_fallback(full_path: str) -> FileResponse:
        candidate = root / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(root / "index.html")

