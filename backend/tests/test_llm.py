"""The desk can switch models, and a summary does not change the board."""

import json

from tests.test_capture import StubModel, _client

SECRET = "sk-live-demo-not-a-real-key"


def _switch(provider: str, **extra) -> dict:
    body = {
        "provider": provider,
        "local_model": "llama3.2",
        "local_base_url": "http://127.0.0.1:11434",
        "external_model": "gpt-4o-mini",
        "external_base_url": "https://api.openai.com/v1",
        "api_key": None,
    }
    body.update(extra)
    return body


def test_the_key_is_kept_in_memory_and_left_out_of_the_response(tmp_path):
    with _client(tmp_path, llm_provider="fallback") as client:
        saved = client.put("/api/llm", json=_switch("openai", api_key=SECRET))
        assert saved.status_code == 200
        assert SECRET not in saved.text
        body = saved.json()
        assert body["provider"] == "openai"
        assert body["model"] == "gpt-4o-mini"
        assert body["key_set"] is True
        assert body["capture"] == "model"
        assert "api_key" not in body

        health = client.get("/api/health")
        assert SECRET not in health.text
        assert health.json()["llm_provider"] == "openai"
        assert health.json()["llm_model"] == "gpt-4o-mini"
        assert health.json()["capture"] == "model"

        again = client.put("/api/llm", json=_switch("openai", api_key=""))
        assert again.status_code == 200
        assert again.json()["key_set"] is True
        assert client.app.state.llm._api_key == SECRET

        listed = client.get("/api/llm")
        assert SECRET not in listed.text
        assert listed.json()["key_set"] is True


def test_rules_mode_stops_the_network_and_a_bad_address_is_rejected(tmp_path):
    with _client(tmp_path, llm_provider="fallback") as client:
        switched = client.put("/api/llm", json=_switch("fallback"))
        assert switched.status_code == 200
        assert switched.json()["capture"] == "rules"
        assert client.get("/api/health").json()["capture"] == "rules"

        drafted = client.post(
            "/api/capture",
            json={"text": "Check the 793F brakes on bench 3 before 6am"},
        )
        assert drafted.status_code == 200
        assert drafted.json()["interpreter"] == "fallback"
        assert drafted.json()["draft"]["asset"] == "793F"

        rejected = client.put(
            "/api/llm",
            json=_switch("openai", external_base_url="ftp://nope", api_key=SECRET),
        )
        assert rejected.status_code == 422
        assert client.get("/api/health").json()["capture"] == "rules"


def test_a_model_summary_is_not_saved(tmp_path):
    stub = StubModel(json.dumps({"summary": "The 793F needs brakes before the shift."}))
    with _client(tmp_path, provider=stub) as client:
        client.post("/api/tasks", json={"title": "Inspect 793F brakes", "asset": "793F"})
        body = client.post("/api/summary").json()
        assert body["interpreter"] == "llm"
        assert body["warning"] is None
        assert body["text"] == "The 793F needs brakes before the shift."
        assert stub.calls == 1
        assert "793F" in stub.user
        assert len(client.get("/api/tasks").json()) == 1


def test_a_failed_summary_counts_the_board_and_leaves_it_alone(tmp_path):
    stub = StubModel(error=TimeoutError("slow"))
    with _client(tmp_path, provider=stub) as client:
        client.post(
            "/api/tasks",
            json={"title": "Inspect 793F brakes", "asset": "793F", "priority": "critical"},
        )
        before = client.get("/api/tasks").json()
        body = client.post("/api/summary").json()
        assert body["interpreter"] == "fallback"
        assert "on-site counts" in body["warning"]
        assert "1 open duty" in body["text"]
        assert "793F" in body["text"]
        assert client.get("/api/tasks").json() == before


def test_summary_parser_reads_a_fence():
    from app.llm.parsing import parse_summary

    text = parse_summary('```json\n{"summary": "Two open on the shovel."}\n```')
    assert text == "Two open on the shovel."
