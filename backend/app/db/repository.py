"""SQLite storage for one site desk.

This is the only module that knows SQL. A Postgres repository can offer the
same four methods later without the API changing.
"""

import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from app.domain.models import Status, Task

_SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    notes TEXT,
    status TEXT NOT NULL CHECK (status IN ('open', 'done')),
    priority TEXT NOT NULL CHECK (priority IN ('low', 'medium', 'high', 'critical')),
    category TEXT NOT NULL CHECK (
        category IN (
            'safety', 'maintenance', 'production',
            'environment', 'compliance', 'uncategorized'
        )
    ),
    location TEXT,
    asset TEXT,
    due_at TEXT,
    needs_review INTEGER NOT NULL DEFAULT 0 CHECK (needs_review IN (0, 1)),
    source TEXT NOT NULL CHECK (source IN ('manual', 'capture')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


def _to_task(row: sqlite3.Row) -> Task:
    payload = dict(row)
    payload["needs_review"] = bool(payload["needs_review"])
    return Task.model_validate(payload)


class TaskRepository:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self._lock = threading.Lock()

    def init(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock, self._session() as connection:
            connection.execute("PRAGMA journal_mode=WAL;")
            connection.execute(_SCHEMA)

    def count(self) -> int:
        with self._lock, self._session() as connection:
            row = connection.execute("SELECT COUNT(*) AS n FROM tasks").fetchone()
            return int(row["n"])

    def list_tasks(self, status: Status | None = None) -> list[Task]:
        query = """
            SELECT
                id, title, notes, status, priority, category, location, asset,
                due_at, needs_review, source, created_at, updated_at
            FROM tasks
        """
        params: tuple[str, ...] = ()
        if status is not None:
            query += " WHERE status = ?"
            params = (status.value,)
        query += """
            ORDER BY
                CASE status WHEN 'open' THEN 0 ELSE 1 END,
                CASE WHEN due_at IS NULL THEN 1 ELSE 0 END,
                due_at ASC,
                created_at DESC
        """
        with self._lock, self._session() as connection:
            rows = connection.execute(query, params).fetchall()
        return [_to_task(row) for row in rows]

    def get(self, task_id: str) -> Task | None:
        with self._lock, self._session() as connection:
            row = connection.execute(
                """
                SELECT
                    id, title, notes, status, priority, category, location, asset,
                    due_at, needs_review, source, created_at, updated_at
                FROM tasks
                WHERE id = ?
                """,
                (task_id,),
            ).fetchone()
        if row is None:
            return None
        return _to_task(row)

    def insert(self, task: Task) -> None:
        with self._lock, self._session() as connection:
            connection.execute(
                """
                INSERT INTO tasks (
                    id, title, notes, status, priority, category, location, asset,
                    due_at, needs_review, source, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                _values(task),
            )

    def update(self, task: Task) -> None:
        with self._lock, self._session() as connection:
            connection.execute(
                """
                UPDATE tasks SET
                    title = ?, notes = ?, status = ?, priority = ?, category = ?,
                    location = ?, asset = ?, due_at = ?, needs_review = ?,
                    source = ?, created_at = ?, updated_at = ?
                WHERE id = ?
                """,
                _values(task)[1:] + (task.id,),
            )

    def delete(self, task_id: str) -> bool:
        with self._lock, self._session() as connection:
            cursor = connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            return cursor.rowcount > 0

    @contextmanager
    def _session(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()


def _values(task: Task) -> tuple:
    return (
        task.id,
        task.title,
        task.notes,
        task.status.value,
        task.priority.value,
        task.category.value,
        task.location,
        task.asset,
        task.due_at.isoformat() if task.due_at else None,
        int(task.needs_review),
        task.source.value,
        task.created_at.isoformat(),
        task.updated_at.isoformat(),
    )
