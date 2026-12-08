"""Application wiring.

HTTP routes stay thin. They call a task service, and the service calls a
repository. Nothing in the API imports sqlite3.
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import health, tasks
from app.clock import now_at_site
from app.config import Settings
from app.db.repository import TaskRepository
from app.db.seed import seed_board
from app.services.tasks import TaskNotFound, TaskService


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    repo = TaskRepository(settings.resolved_database_path())
    task_service = TaskService(repo, settings.site_timezone)

    app = FastAPI(
        title="Pitboard",
        summary="Shift task board for an open-pit mine desk.",
        version="0.1.0",
    )
    app.state.settings = settings
    app.state.repo = repo
    app.state.tasks = task_service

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

    app.include_router(health.router, prefix="/api")
    app.include_router(tasks.router, prefix="/api")

    # An empty desk is seeded once, with times relative to the site clock,
    # so the first launch is a shift already in progress. Tests turn this off.
    repo.init()
    if settings.seed_on_empty and repo.count() == 0:
        seed_board(task_service, now_at_site(settings.site_timezone))

    return app
