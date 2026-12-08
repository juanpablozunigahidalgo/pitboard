"""Task storage for one site desk.

Local default is SQLite. Set DATABASE_URL to a Postgres URL (Neon free works)
for a live deploy. This is the only module that speaks SQL.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

from app.domain.assets import Asset, AssetSpecs
from app.domain.models import Criterion, Safety, Status, Task
from app.llm.instruction import DEFAULT_INSTRUCTION

_TASK_COLUMNS = """
    id, title, notes, status, priority, category, location, asset,
    due_at, needs_review, source, created_at, updated_at,
    criterion, reason, guide, guide_heading, estimate_hours, safety
"""

_EXTRA_COLUMNS = {
    "criterion": "TEXT",
    "reason": "TEXT",
    "guide": "TEXT",
    "guide_heading": "TEXT",
    "estimate_hours": "DOUBLE PRECISION",
    "safety": "TEXT",
}

_SQLITE_SCHEMA = """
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
    updated_at TEXT NOT NULL,
    criterion TEXT,
    reason TEXT,
    guide TEXT,
    guide_heading TEXT,
    estimate_hours REAL,
    safety TEXT
);

CREATE TABLE IF NOT EXISTS desk_instruction (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    body TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS assets (
    id TEXT PRIMARY KEY,
    model_name TEXT NOT NULL,
    kind TEXT NOT NULL,
    manufacturer TEXT NOT NULL DEFAULT 'Unknown',
    description TEXT,
    specs TEXT NOT NULL DEFAULT '{}'
);
"""

_PG_TASKS = """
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
    needs_review BOOLEAN NOT NULL DEFAULT FALSE,
    source TEXT NOT NULL CHECK (source IN ('manual', 'capture')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    criterion TEXT,
    reason TEXT,
    guide TEXT,
    guide_heading TEXT,
    estimate_hours DOUBLE PRECISION,
    safety TEXT
)
"""

_PG_INSTRUCTION = """
CREATE TABLE IF NOT EXISTS desk_instruction (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    body TEXT NOT NULL
)
"""

_PG_ASSETS = """
CREATE TABLE IF NOT EXISTS assets (
    id TEXT PRIMARY KEY,
    model_name TEXT NOT NULL,
    kind TEXT NOT NULL,
    manufacturer TEXT NOT NULL DEFAULT 'Unknown',
    description TEXT,
    specs TEXT NOT NULL DEFAULT '{}'
)
"""

_ASSET_COLUMNS = "id, model_name, kind, manufacturer, description, specs"

_ASSET_EXTRA = {
    "manufacturer": "TEXT",
    "specs": "TEXT",
}


def _to_task(row: Any) -> Task:
    payload = dict(row)
    payload["needs_review"] = bool(payload["needs_review"])
    if not payload.get("criterion"):
        payload["criterion"] = Criterion.unset.value
    if payload.get("safety") not in {item.value for item in Safety}:
        payload["safety"] = Safety.medium.value
    return Task.model_validate(payload)


class TaskRepository:
    def __init__(
        self,
        path: Path | None = None,
        *,
        database_url: str | None = None,
    ) -> None:
        if database_url:
            self.database_url = database_url
            self.path = None
            self._pg = True
            self._ph = "%s"
        elif path is not None:
            self.database_url = None
            self.path = Path(path)
            self._pg = False
            self._ph = "?"
        else:
            raise ValueError("Pass a SQLite path or a DATABASE_URL.")
        self._lock = threading.Lock()

    @classmethod
    def open(cls, settings: Any) -> TaskRepository:
        url = str(getattr(settings, "database_url", "") or "").strip()
        if url:
            return cls(database_url=url)
        return cls(path=settings.resolved_database_path())

    def init(self) -> None:
        with self._lock, self._session() as connection:
            if self._pg:
                connection.execute(_PG_TASKS)
                connection.execute(_PG_INSTRUCTION)
                connection.execute(_PG_ASSETS)
            else:
                assert self.path is not None
                self.path.parent.mkdir(parents=True, exist_ok=True)
                connection.execute("PRAGMA journal_mode=WAL;")
                connection.executescript(_SQLITE_SCHEMA)
            _ensure_columns(connection, self._pg)
            _ensure_asset_columns(connection, self._pg)
            _backfill_safety(connection, self._ph)
            _upgrade_builtin_instruction(connection, self._ph)

    def count(self) -> int:
        with self._lock, self._session() as connection:
            row = connection.execute("SELECT COUNT(*) AS n FROM tasks").fetchone()
            return int(row["n"])

    def list_tasks(
        self,
        status: Status | None = None,
        *,
        now: datetime | None = None,
    ) -> list[Task]:
        query = f"SELECT {_TASK_COLUMNS} FROM tasks"
        params: list[Any] = []
        if status is not None:
            query += f" WHERE status = {self._ph}"
            params.append(status.value)
        moment = now.isoformat() if now is not None else ""
        params.append(moment)
        query += f"""
            ORDER BY
                CASE status WHEN 'open' THEN 0 ELSE 1 END,
                CASE
                    WHEN safety = 'live_risk' THEN 0
                    WHEN priority = 'critical' THEN 1
                    WHEN safety = 'high' OR priority = 'high' THEN 2
                    WHEN safety = 'low' AND priority = 'low' THEN 4
                    ELSE 3
                END,
                CASE
                    WHEN status = 'open' AND due_at IS NOT NULL AND due_at < {self._ph} THEN 0
                    ELSE 1
                END,
                CASE WHEN due_at IS NULL THEN 1 ELSE 0 END,
                due_at ASC,
                created_at DESC
        """
        with self._lock, self._session() as connection:
            rows = connection.execute(query, params).fetchall()
        return [_to_task(row) for row in rows]

    def get_instruction(self) -> str:
        with self._lock, self._session() as connection:
            row = connection.execute(
                "SELECT body FROM desk_instruction WHERE id = 1"
            ).fetchone()
        if row is None or not str(row["body"]).strip():
            return DEFAULT_INSTRUCTION
        return str(row["body"])

    def save_instruction(self, body: str) -> str:
        cleaned = body.strip()
        if not cleaned:
            raise ValueError("Write the instruction the model should follow.")
        with self._lock, self._session() as connection:
            if self._pg:
                connection.execute(
                    """
                    INSERT INTO desk_instruction (id, body) VALUES (%s, %s)
                    ON CONFLICT (id) DO UPDATE SET body = EXCLUDED.body
                    """,
                    (1, cleaned),
                )
            else:
                connection.execute(
                    """
                    INSERT INTO desk_instruction (id, body) VALUES (1, ?)
                    ON CONFLICT(id) DO UPDATE SET body = excluded.body
                    """,
                    (cleaned,),
                )
        return cleaned

    def reset_instruction(self) -> str:
        return self.save_instruction(DEFAULT_INSTRUCTION)

    def get(self, task_id: str) -> Task | None:
        with self._lock, self._session() as connection:
            row = connection.execute(
                f"SELECT {_TASK_COLUMNS} FROM tasks WHERE id = {self._ph}",
                (task_id,),
            ).fetchone()
        if row is None:
            return None
        return _to_task(row)

    def insert(self, task: Task) -> None:
        marks = ", ".join([self._ph] * 19)
        with self._lock, self._session() as connection:
            connection.execute(
                f"""
                INSERT INTO tasks (
                    id, title, notes, status, priority, category, location, asset,
                    due_at, needs_review, source, created_at, updated_at,
                    criterion, reason, guide, guide_heading, estimate_hours, safety
                ) VALUES ({marks})
                """,
                _values(task, postgres=self._pg),
            )

    def update(self, task: Task) -> None:
        with self._lock, self._session() as connection:
            connection.execute(
                f"""
                UPDATE tasks SET
                    title = {self._ph}, notes = {self._ph}, status = {self._ph},
                    priority = {self._ph}, category = {self._ph},
                    location = {self._ph}, asset = {self._ph}, due_at = {self._ph},
                    needs_review = {self._ph}, source = {self._ph},
                    created_at = {self._ph}, updated_at = {self._ph},
                    criterion = {self._ph}, reason = {self._ph}, guide = {self._ph},
                    guide_heading = {self._ph}, estimate_hours = {self._ph},
                    safety = {self._ph}
                WHERE id = {self._ph}
                """,
                _values(task, postgres=self._pg)[1:] + (task.id,),
            )

    def delete(self, task_id: str) -> bool:
        with self._lock, self._session() as connection:
            cursor = connection.execute(
                f"DELETE FROM tasks WHERE id = {self._ph}",
                (task_id,),
            )
            return cursor.rowcount > 0

    def remap_task_assets(self, mapping: dict[str, str]) -> int:
        """Rewrite legacy machine nicknames to OP company numbers."""
        changed = 0
        with self._lock, self._session() as connection:
            for old, new in mapping.items():
                cursor = connection.execute(
                    f"""
                    UPDATE tasks SET asset = {self._ph}
                    WHERE upper(asset) = {self._ph}
                    """,
                    (new, old.upper()),
                )
                changed += cursor.rowcount
        return changed

    def asset_count(self) -> int:
        with self._lock, self._session() as connection:
            row = connection.execute("SELECT COUNT(*) AS n FROM assets").fetchone()
            return int(row["n"])

    def list_assets(self) -> list[Asset]:
        with self._lock, self._session() as connection:
            rows = connection.execute(
                f"SELECT {_ASSET_COLUMNS} FROM assets ORDER BY id ASC"
            ).fetchall()
        return [_to_asset(row) for row in rows]

    def get_asset(self, asset_id: str) -> Asset | None:
        with self._lock, self._session() as connection:
            row = connection.execute(
                f"SELECT {_ASSET_COLUMNS} FROM assets WHERE id = {self._ph}",
                (asset_id.upper(),),
            ).fetchone()
        if row is None:
            return None
        return _to_asset(row)

    def insert_asset(self, asset: Asset) -> None:
        with self._lock, self._session() as connection:
            connection.execute(
                f"""
                INSERT INTO assets
                    (id, model_name, kind, manufacturer, description, specs)
                VALUES
                    ({self._ph}, {self._ph}, {self._ph}, {self._ph}, {self._ph}, {self._ph})
                """,
                (
                    asset.id,
                    asset.model_name,
                    asset.kind,
                    asset.manufacturer,
                    asset.description,
                    json.dumps(asset.specs.model_dump()),
                ),
            )

    def update_asset(self, asset: Asset) -> None:
        with self._lock, self._session() as connection:
            connection.execute(
                f"""
                UPDATE assets SET model_name = {self._ph}, kind = {self._ph},
                    manufacturer = {self._ph}, description = {self._ph},
                    specs = {self._ph}
                WHERE id = {self._ph}
                """,
                (
                    asset.model_name,
                    asset.kind,
                    asset.manufacturer,
                    asset.description,
                    json.dumps(asset.specs.model_dump()),
                    asset.id,
                ),
            )

    def delete_asset(self, asset_id: str) -> bool:
        with self._lock, self._session() as connection:
            cursor = connection.execute(
                f"DELETE FROM assets WHERE id = {self._ph}",
                (asset_id.upper(),),
            )
            return cursor.rowcount > 0

    @contextmanager
    def _session(self) -> Iterator[Any]:
        if self._pg:
            import psycopg
            from psycopg.rows import dict_row

            connection = psycopg.connect(self.database_url, row_factory=dict_row)
            try:
                yield connection
                connection.commit()
            except Exception:
                connection.rollback()
                raise
            finally:
                connection.close()
            return

        assert self.path is not None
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


def _values(task: Task, *, postgres: bool) -> tuple:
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
        task.needs_review if postgres else int(task.needs_review),
        task.source.value,
        task.created_at.isoformat(),
        task.updated_at.isoformat(),
        task.criterion.value,
        task.reason,
        task.guide,
        task.guide_heading,
        task.estimate_hours,
        task.safety.value,
    )


def _backfill_safety(connection: Any, placeholder: str) -> None:
    connection.execute(
        """
        UPDATE tasks SET safety = 'live_risk'
        WHERE safety IS NULL AND (
            lower(title) LIKE '%brake%'
            OR lower(title) LIKE '%chock%'
            OR criterion = 'safety' AND priority = 'critical'
        )
        """
    )
    connection.execute(
        """
        UPDATE tasks SET safety = 'high'
        WHERE safety IS NULL AND (priority = 'high' OR category = 'safety')
        """
    )
    connection.execute(
        "UPDATE tasks SET safety = 'low' WHERE safety IS NULL AND priority = 'low'"
    )
    connection.execute("UPDATE tasks SET safety = 'medium' WHERE safety IS NULL")
    _ = placeholder


def _upgrade_builtin_instruction(connection: Any, placeholder: str) -> None:
    row = connection.execute("SELECT body FROM desk_instruction WHERE id = 1").fetchone()
    if row is None:
        return
    body = str(row["body"])
    old_scale = "live_risk" not in body and "live risk" not in body.lower()
    mixed_scale = "someone gets hurt" in body
    if body.startswith("# Site") and (old_scale or mixed_scale):
        connection.execute(
            f"UPDATE desk_instruction SET body = {placeholder} WHERE id = 1",
            (DEFAULT_INSTRUCTION,),
        )


def _to_asset(row: Any) -> Asset:
    payload = dict(row)
    raw = payload.get("specs") or "{}"
    if isinstance(raw, dict):
        specs = AssetSpecs.model_validate(raw)
    else:
        try:
            specs = AssetSpecs.model_validate(json.loads(raw))
        except (TypeError, ValueError, json.JSONDecodeError):
            specs = AssetSpecs()
    payload["specs"] = specs
    if not payload.get("manufacturer"):
        payload["manufacturer"] = "Unknown"
    return Asset.model_validate(payload)


def _ensure_asset_columns(connection: Any, postgres: bool) -> None:
    if postgres:
        rows = connection.execute(
            """
            SELECT column_name AS name
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = 'assets'
            """
        ).fetchall()
        have = {row["name"] for row in rows}
        defaults = {
            "manufacturer": (
                "ALTER TABLE assets ADD COLUMN manufacturer TEXT NOT NULL DEFAULT 'Unknown'"
            ),
            "specs": "ALTER TABLE assets ADD COLUMN specs TEXT NOT NULL DEFAULT '{}'",
        }
        for name, statement in defaults.items():
            if name not in have:
                connection.execute(statement)
        return

    have = {row["name"] for row in connection.execute("PRAGMA table_info(assets)")}
    if "manufacturer" not in have:
        connection.execute(
            "ALTER TABLE assets ADD COLUMN manufacturer TEXT NOT NULL DEFAULT 'Unknown'"
        )
    if "specs" not in have:
        connection.execute("ALTER TABLE assets ADD COLUMN specs TEXT NOT NULL DEFAULT '{}'")


def _ensure_columns(connection: Any, postgres: bool) -> None:
    if postgres:
        rows = connection.execute(
            """
            SELECT column_name AS name
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = 'tasks'
            """
        ).fetchall()
        have = {row["name"] for row in rows}
        for name, column_type in _EXTRA_COLUMNS.items():
            if name not in have:
                connection.execute(f"ALTER TABLE tasks ADD COLUMN {name} {column_type}")
        return

    have = {row["name"] for row in connection.execute("PRAGMA table_info(tasks)")}
    sqlite_types = {
        "criterion": "TEXT",
        "reason": "TEXT",
        "guide": "TEXT",
        "guide_heading": "TEXT",
        "estimate_hours": "REAL",
        "safety": "TEXT",
    }
    for name, column_type in sqlite_types.items():
        if name not in have:
            connection.execute(f"ALTER TABLE tasks ADD COLUMN {name} {column_type}")
