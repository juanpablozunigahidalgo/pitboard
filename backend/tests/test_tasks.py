from fastapi.testclient import TestClient

from app.config import Settings
from app.factory import create_app


def test_health_names_the_site(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["site_name"] == "North Ridge Open Pit"
    assert body["site_timezone"] == "Australia/Perth"


def test_create_list_edit_close_and_delete(client):
    created = client.post(
        "/api/tasks",
        json={
            "title": "  Inspect 793F brakes  ",
            "notes": "Pulling left",
            "priority": "high",
            "category": "maintenance",
            "location": "Bench 4",
            "asset": "793f",
        },
    )
    assert created.status_code == 201
    task = created.json()
    assert task["title"] == "Inspect 793F brakes"
    assert task["asset"] == "793F"
    assert task["status"] == "open"
    assert task["source"] == "manual"
    assert task["needs_review"] is False

    listed = client.get("/api/tasks")
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [task["id"]]

    edited = client.patch(
        f"/api/tasks/{task['id']}",
        json={"notes": "Pulling left on the ramp", "priority": "critical"},
    )
    assert edited.status_code == 200
    assert edited.json()["notes"] == "Pulling left on the ramp"
    assert edited.json()["priority"] == "critical"
    assert edited.json()["title"] == "Inspect 793F brakes"

    closed = client.patch(f"/api/tasks/{task['id']}", json={"status": "done"})
    assert closed.status_code == 200
    assert closed.json()["status"] == "done"
    assert client.get("/api/tasks?status=open").json() == []
    assert len(client.get("/api/tasks?status=done").json()) == 1

    deleted = client.delete(f"/api/tasks/{task['id']}")
    assert deleted.status_code == 204
    assert client.get("/api/tasks").json() == []


def test_missing_task_is_a_404(client):
    assert client.patch("/api/tasks/missing", json={"title": "Nope"}).status_code == 404
    assert client.delete("/api/tasks/missing").status_code == 404


def test_blank_title_is_rejected(client):
    response = client.post("/api/tasks", json={"title": "   "})
    assert response.status_code == 422


def test_naive_due_time_is_read_as_site_time(client):
    response = client.post(
        "/api/tasks",
        json={"title": "Dust run on haul road 2", "due_at": "2026-12-09T06:00:00"},
    )
    assert response.status_code == 201
    assert response.json()["due_at"] == "2026-12-09T06:00:00+08:00"


def test_open_tasks_sort_ahead_of_done_ones(client):
    later = client.post(
        "/api/tasks",
        json={"title": "Sample return water", "due_at": "2026-12-10T09:00:00+08:00"},
    ).json()
    sooner = client.post(
        "/api/tasks",
        json={"title": "Chock the truck", "due_at": "2026-12-09T06:00:00+08:00"},
    ).json()
    finished = client.post(
        "/api/tasks",
        json={
            "title": "Walk the ramp",
            "status": "done",
            "due_at": "2026-12-08T05:00:00+08:00",
        },
    ).json()

    titles = [item["title"] for item in client.get("/api/tasks").json()]
    assert titles == [sooner["title"], later["title"], finished["title"]]


def test_critical_work_sorts_ahead_of_an_earlier_medium_job(client):
    client.post(
        "/api/tasks",
        json={
            "title": "Clear spray nozzles",
            "priority": "medium",
            "due_at": "2026-12-09T06:00:00+08:00",
        },
    )
    client.post(
        "/api/tasks",
        json={
            "title": "Hold the 793F for brakes",
            "priority": "critical",
            "due_at": "2026-12-12T06:00:00+08:00",
        },
    )
    titles = [item["title"] for item in client.get("/api/tasks").json()]
    assert titles[0] == "Hold the 793F for brakes"


def test_a_live_risk_sorts_ahead_of_a_must_attend_job(client):
    client.post(
        "/api/tasks",
        json={"title": "Change a gearbox", "priority": "critical", "safety": "low"},
    )
    client.post(
        "/api/tasks",
        json={"title": "Brakes pulling left", "priority": "medium", "safety": "live_risk"},
    )
    titles = [item["title"] for item in client.get("/api/tasks").json()]
    assert titles[0] == "Brakes pulling left"


def test_clearing_notes_stores_null(client):
    task = client.post("/api/tasks", json={"title": "Close PTW-1844", "notes": "Open"}).json()
    cleared = client.patch(f"/api/tasks/{task['id']}", json={"notes": "  "})
    assert cleared.status_code == 200
    assert cleared.json()["notes"] is None


def test_empty_database_is_seeded_once(tmp_path):
    settings = Settings(
        database_path=str(tmp_path / "seeded.sqlite3"),
        seed_on_empty=True,
        _env_file=None,
    )
    with TestClient(create_app(settings)) as first:
        tasks = first.get("/api/tasks").json()
    assert len(tasks) >= 8
    assert any(item["asset"] == "OP20181201" for item in tasks)
    assert any(item["status"] == "done" for item in tasks)
    assert any(item["priority"] == "critical" and item["status"] == "open" for item in tasks)

    with TestClient(create_app(settings)) as second:
        again = second.get("/api/tasks").json()
    assert len(again) == len(tasks)


def test_legacy_nicknames_remap_to_op_numbers(tmp_path):
    settings = Settings(
        database_path=str(tmp_path / "remap.sqlite3"),
        seed_on_empty=False,
        _env_file=None,
    )
    with TestClient(create_app(settings)) as client:
        client.post(
            "/api/assets",
            json={
                "id": "OP20181201",
                "model_name": "Cat 793F",
                "kind": "Haul truck",
                "manufacturer": "Caterpillar",
            },
        )
        client.post(
            "/api/tasks",
            json={"title": "Old chock", "asset": "793F", "priority": "critical"},
        )
        # Remap runs on app boot; force a fresh app on the same DB.
    with TestClient(
        create_app(
            Settings(
                database_path=str(tmp_path / "remap.sqlite3"),
                seed_on_empty=True,
                _env_file=None,
            )
        )
    ) as client:
        tasks = client.get("/api/tasks").json()
        assert any(item["asset"] == "OP20181201" for item in tasks)
        assert not any(item["asset"] == "793F" for item in tasks)
