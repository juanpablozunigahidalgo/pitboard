"""Task rules that sit between HTTP and SQLite."""

from datetime import datetime
from uuid import uuid4

from app.clock import ensure_site_zone, now_at_site
from app.db.repository import TaskRepository
from app.domain.models import Status, Task, TaskIn, TaskPatch


class TaskNotFound(Exception):
    def __init__(self, task_id: str) -> None:
        self.task_id = task_id
        super().__init__(task_id)


class TaskService:
    def __init__(self, repo: TaskRepository, tz_name: str) -> None:
        self.repo = repo
        self.tz_name = tz_name

    def list_tasks(self, status: Status | None = None) -> list[Task]:
        return self.repo.list_tasks(status, now=now_at_site(self.tz_name))

    def create(self, incoming: TaskIn, *, now: datetime | None = None) -> Task:
        moment = now or now_at_site(self.tz_name)
        task = Task(
            id=str(uuid4()),
            title=incoming.title,
            notes=incoming.notes,
            status=incoming.status,
            priority=incoming.priority,
            category=incoming.category,
            location=incoming.location,
            asset=incoming.asset.upper() if incoming.asset else None,
            due_at=ensure_site_zone(incoming.due_at, self.tz_name),
            needs_review=incoming.needs_review,
            source=incoming.source,
            criterion=incoming.criterion,
            safety=incoming.safety,
            reason=incoming.reason,
            guide=incoming.guide,
            guide_heading=incoming.guide_heading,
            estimate_hours=incoming.estimate_hours,
            created_at=moment,
            updated_at=moment,
        )
        self.repo.insert(task)
        return task

    def update(self, task_id: str, patch: TaskPatch, *, now: datetime | None = None) -> Task:
        current = self.repo.get(task_id)
        if current is None:
            raise TaskNotFound(task_id)
        changes = patch.model_dump(exclude_unset=True)
        if "due_at" in changes:
            changes["due_at"] = ensure_site_zone(changes["due_at"], self.tz_name)
        if isinstance(changes.get("asset"), str):
            changes["asset"] = changes["asset"].upper()
        updated = current.model_copy(
            update={**changes, "updated_at": now or now_at_site(self.tz_name)}
        )
        self.repo.update(updated)
        return updated

    def delete(self, task_id: str) -> None:
        if not self.repo.delete(task_id):
            raise TaskNotFound(task_id)
