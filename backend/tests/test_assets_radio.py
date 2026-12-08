"""Fleet CRUD and radio interview for the maintenance desk."""

import json

from fastapi.testclient import TestClient

from app.config import Settings
from app.factory import create_app


class StubModel:
    def __init__(self, content: str) -> None:
        self.content = content
        self.calls = 0

    async def complete(self, system: str, user: str) -> str:
        self.calls += 1
        return self.content


def _client(tmp_path, provider=None, seed=False):
    settings = Settings(
        database_path=str(tmp_path / "radio.sqlite3"),
        seed_on_empty=seed,
        _env_file=None,
    )
    if provider is None:
        app = create_app(settings)
    else:
        app = create_app(settings, provider=provider)
    return TestClient(app)


def _draft_json(**overrides) -> str:
    payload = {
        "title": "Inspect Cat 793F brakes",
        "notes": "Pulling left",
        "priority": "high",
        "category": "maintenance",
        "location": "Bench 3",
        "asset": "OP20181201",
        "due_at": "2026-12-09T06:00:00+08:00",
        "needs_review": False,
        "status": "open",
        "safety": "high",
        "criterion": "safety",
        "reason": "Brakes",
    }
    payload.update(overrides)
    return json.dumps(payload)


def _seed_unit(client: TestClient) -> None:
    created = client.post(
        "/api/assets",
        json={
            "id": "OP20181201",
            "model_name": "Cat 793F",
            "kind": "Haul truck",
            "manufacturer": "Caterpillar",
            "description": "Primary ore haul",
            "specs": {
                "year_manufactured": 2018,
                "payload_tonnes": 226,
                "bucket_m3": None,
                "gross_power_kw": 1976,
                "empty_weight_kg": 167833,
                "max_speed_kmh": 60,
                "fuel": "diesel",
                "drive": "mechanical",
                "tire_or_undercarriage": "59/80R63",
                "notes": "Ultra-class rigid frame dump truck.",
            },
        },
    )
    assert created.status_code == 201


def test_fleet_seed_and_crud(tmp_path):
    with _client(tmp_path, seed=True) as client:
        listed = client.get("/api/assets")
        assert listed.status_code == 200
        fleet = listed.json()
        assert len(fleet) >= 5
        ids = {item["id"] for item in fleet}
        assert "OP20203344" in ids
        sample = next(item for item in fleet if item["id"] == "OP20203344")
        assert sample["manufacturer"] == "Komatsu"
        assert sample["specs"]["year_manufactured"] == 2020
        assert sample["specs"]["payload_tonnes"] == 290

        bad = client.post(
            "/api/assets",
            json={
                "id": "793F-3",
                "model_name": "Cat 793F",
                "kind": "Haul truck",
                "manufacturer": "Caterpillar",
            },
        )
        assert bad.status_code == 422

        created = client.post(
            "/api/assets",
            json={
                "id": "op20219901",
                "model_name": "Cat 16M",
                "kind": "Grader",
                "manufacturer": "Caterpillar",
                "description": "Haul road grade",
                "specs": {
                    "year_manufactured": 2021,
                    "payload_tonnes": None,
                    "bucket_m3": None,
                    "gross_power_kw": 216,
                    "empty_weight_kg": 27200,
                    "max_speed_kmh": 53,
                    "fuel": "diesel",
                    "drive": "articulated",
                    "tire_or_undercarriage": "23.5R25",
                    "notes": None,
                },
            },
        )
        assert created.status_code == 201
        assert created.json()["id"] == "OP20219901"
        assert created.json()["specs"]["gross_power_kw"] == 216

        again = client.post(
            "/api/assets",
            json={
                "id": "OP20219901",
                "model_name": "Dup",
                "kind": "Grader",
                "manufacturer": "Caterpillar",
            },
        )
        assert again.status_code == 409

        patched = client.patch(
            "/api/assets/OP20219901",
            json={"description": "North road only", "specs": {"fuel": "diesel"}},
        )
        assert patched.status_code == 200
        assert patched.json()["description"] == "North road only"
        assert patched.json()["specs"]["gross_power_kw"] == 216

        deleted = client.delete("/api/assets/OP20219901")
        assert deleted.status_code == 204
        remaining = {item["id"] for item in client.get("/api/assets").json()}
        assert "OP20219901" not in remaining


def test_radio_asks_for_unit_then_files_in_review(tmp_path):
    stub = StubModel(_draft_json(asset=None, safety="medium", priority="medium"))
    with _client(tmp_path, provider=stub) as client:
        _seed_unit(client)
        first = client.post(
            "/api/radio/start",
            json={"text": "Brakes pulling left on bench 3 before 6am", "review": True},
        )
        assert first.status_code == 200
        body = first.json()
        assert body["status"] == "asking"
        assert "Which unit" in (body["question"] or "")
        session = body["session_id"]

        second = client.post(
            f"/api/radio/{session}/reply",
            json={"text": "OP20181201"},
        )
        assert second.status_code == 200
        done = second.json()
        assert done["status"] == "ready"
        assert done["draft"]["asset"] == "OP20181201"
        assert client.get("/api/tasks").json() == []


def test_radio_matches_model_nickname_and_auto_files(tmp_path):
    stub = StubModel(
        _draft_json(
            title="Attend 793F brake failure",
            asset=None,
            safety="medium",
            priority="medium",
            criterion="unset",
        )
    )
    with _client(tmp_path, provider=stub) as client:
        _seed_unit(client)
        result = client.post(
            "/api/radio/start",
            json={
                "text": "793F brakes failed on bench 3, safety critical, attend now",
                "review": False,
            },
        )
        assert result.status_code == 200
        body = result.json()
        assert body["status"] == "saved"
        assert body["task_id"]
        assert body["draft"]["safety"] == "live_risk"
        assert body["draft"]["priority"] == "critical"
        assert body["draft"]["asset"] == "OP20181201"
        tasks = client.get("/api/tasks").json()
        assert len(tasks) == 1
        assert tasks[0]["id"] == body["task_id"]


def _seed_two_cats(client: TestClient) -> None:
    for payload in (
        {
            "id": "OP20181201",
            "model_name": "Cat 793F",
            "kind": "Haul truck",
            "manufacturer": "Caterpillar",
            "description": "Primary ore haul. Park-up 1 and 2.",
            "specs": {"year_manufactured": 2018, "payload_tonnes": 226},
        },
        {
            "id": "OP20191202",
            "model_name": "Cat 793F",
            "kind": "Haul truck",
            "manufacturer": "Caterpillar",
            "description": "Second 793F on the north circuit.",
            "specs": {"year_manufactured": 2019, "payload_tonnes": 226},
        },
        {
            "id": "OP20203344",
            "model_name": "Komatsu 930E-5",
            "kind": "Haul truck",
            "manufacturer": "Komatsu",
            "description": "South ramp waste haul.",
            "specs": {"year_manufactured": 2020, "payload_tonnes": 290},
        },
    ):
        assert client.post("/api/assets", json=payload).status_code == 201


def test_radio_asks_for_op_number_when_caterpillar_is_ambiguous(tmp_path):
    stub = StubModel(_draft_json(asset=None, safety="medium", priority="medium"))
    with _client(tmp_path, provider=stub) as client:
        _seed_two_cats(client)
        first = client.post(
            "/api/radio/start",
            json={
                "text": (
                    "we have two Caterpillar truck with fire and we need just now "
                    "also a review in the brakes because people may be on risk"
                ),
                "review": True,
            },
        )
        assert first.status_code == 200
        body = first.json()
        assert body["status"] == "asking"
        question = body["question"] or ""
        assert "Caterpillar" in question
        assert "company number" in question.lower()
        assert "OP20181201" in question
        assert "OP20191202" in question
        assert "Cat 793F" in question
        # Grader is Caterpillar too, but "truck" should drop it.
        assert "OP20150822" not in question
        assert "Fleet on this desk" not in question

        second = client.post(
            f"/api/radio/{body['session_id']}/reply",
            json={"text": "OP20191202"},
        )
        assert second.status_code == 200
        done = second.json()
        assert done["status"] == "ready"
        assert done["draft"]["asset"] == "OP20191202"


def test_radio_proposes_model_when_two_same_nickname(tmp_path):
    stub = StubModel(_draft_json(asset=None))
    with _client(tmp_path, provider=stub) as client:
        _seed_two_cats(client)
        first = client.post(
            "/api/radio/start",
            json={"text": "793F missing a chock before 6am", "review": True},
        )
        body = first.json()
        assert body["status"] == "asking"
        assert "793F" in (body["question"] or "") or "OP2018" in (body["question"] or "")
        assert "unit number" in (body["question"] or "").lower() or "OP" in (
            body["question"] or ""
        )
