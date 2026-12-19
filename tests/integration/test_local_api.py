from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

import app.main as api


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUTS_API_ACCOUNTS", '{"a":"alpha","b":"beta"}')
    monkeypatch.setattr(api.config, "data_dir", tmp_path)
    monkeypatch.setattr(api, "installed", AsyncMock(return_value=set()))
    with TestClient(api.app, headers={"Authorization": "Bearer alpha"}) as client:
        yield client


def test_isolation_recovery_and_replay(client, monkeypatch):
    route = "/api/v1/"
    assert client.get(route + "memory", headers={"Authorization": ""}).status_code == 401
    result = client.post(route + "documents", files={"file": ("chapter.md", b"# Waves\nWaves carry energy.")})
    assert result.status_code == 200
    monkeypatch.setattr(api.provider, "answer", AsyncMock(side_effect=RuntimeError))
    body = {"question": "What do waves carry?", "request_id": str(uuid4())}
    response = client.post(route + "chat", json=body).json()
    assert response["sources"][0]["section"] == "Waves"
    assert client.post(route + "chat", json=body).json() == response
    assert api.provider.answer.await_count == 1
    assert client.post(route + "chat", json={**body, "question": "different"}).status_code == 409
    other = {"Authorization": "Bearer beta"}
    assert client.get(route + "memory", headers=other).json()["passages"] == []
    assert client.post(route + "chat", headers=other, json=body).status_code == 503
    assert client.post(route + "chat", json={"question": "solve x^2=9"}).json()["answer"] == "x = -3, 3"
    assert client.delete(route + "memory").status_code == 200
    assert not any(client.get(route + "memory").json().values())


def test_complex_request_joins_evidence_and_stops_on_worker_failure(client, monkeypatch):
    import json
    from app.cognition import reasoning

    answer = AsyncMock(return_value="The value is 7.")
    monkeypatch.setattr(api.provider, "answer", answer)
    question = {"question": "Explain step by step how `3*2+1` works."}
    assert client.post("/api/v1/chat", json=question).status_code == 200
    context = json.loads(answer.await_args.args[0][-1]["content"])
    assert context["verified_calculations"] == {"3*2+1": "7"}
    monkeypatch.setattr(reasoning, "_calculate", lambda question: None)
    assert client.post("/api/v1/chat", json=question).status_code == 503
    assert answer.await_count == 1


def test_timeout_is_retryable_and_does_not_commit_partial_turn(client, monkeypatch):
    reply = AsyncMock(side_effect=[api.RequestTimeout("Tutor timed out."), "Recovered."])
    monkeypatch.setattr(api.provider, "answer", reply)
    body = {"question": "Explain diffusion.", "request_id": str(uuid4())}
    assert client.post("/api/v1/chat", json=body).status_code == 504
    assert client.post("/api/v1/chat", json=body).json()["answer"] == "Recovered."
    assert reply.await_count == 2


def test_document_scope_and_unanswerable_questions(client, monkeypatch):
    generate = AsyncMock(side_effect=AssertionError("No model needed for document excerpts"))
    monkeypatch.setattr(api.provider, "answer", generate)
    for name, value in (("current.txt", 42), ("old.md", 19)):
        assert client.post("/api/v1/documents", files={"file": (name, f"Rainfall was {value} mm.".encode())}).is_success
    body = dict(question="What was the rainfall?", document_only=True)
    route = "/api/v1/chat"
    assert client.post(route, json=body).json()["sources"] == []
    result = client.post(route, json={**body, "document": "current.txt"}).json()
    assert result["answer"] == "[1] Rainfall was 42 mm."
    assert client.post(route, json={**body, "request_id": result["request_id"]}).status_code == 409
    assert client.post(route, json={"question": "Where?", "document": "old.md",
                                    "follow_up_to": result["request_id"]}).status_code == 409
    assert client.post(route, json={"question": "Why did rainfall double?", "document": "current.txt"}).json()["sources"] == []
    generate.assert_not_called()


def test_event_reconnect_cleanup(client):
    for _ in range(10):
        with client.websocket_connect("/ws/events", headers={"Authorization": "Bearer alpha"}) as ws:
            assert ws.receive_json()["state"] == "IDLE"
            assert client.post("/api/v1/chat",json={"question":"2+4"}).is_success
            assert ws.receive_json()["state"] == "UNDERSTANDING"
        assert not api.listeners["a"]


def test_review_history_and_events(client):
    with client.websocket_connect("/ws/events", headers={"Authorization": "Bearer alpha"}) as ws:
        assert ws.receive_json() == {"state": "IDLE"}
        assert client.post("/api/v1/chat", json={"question": "2+4"}).status_code == 200
        assert ws.receive_json()["state"] == "UNDERSTANDING"
    quiz = client.post("/api/v1/quiz/generate", json={"skill": "addition"}).json()
    answer = str(sum(int(n) for n in quiz["question"].split() if n.isdigit()))
    data = {"quiz_id": quiz["quiz_id"], "answer": answer}
    result = client.post("/api/v1/quiz/submit", json=data).json()
    assert result["correct"] and result["mastery"] > 0.2
    assert client.post("/api/v1/quiz/submit", json=data).json() == result
    assert client.get("/api/v1/learning/progress").json()[0]["revision_due"]
    pref = {"skill": "addition", "enabled": False}
    assert client.patch("/api/v1/learning/revision", json=pref).status_code == 200
    assert client.get("/api/v1/learning/progress").json()[0]["revision_due"] is None
    pref.update(enabled=True, due="2030-01-01T00:00:00Z")
    assert client.patch("/api/v1/learning/revision", json=pref).status_code == 200
    assert client.get("/api/v1/learning/progress").json()[0]["revision_due"].startswith("2030-01-01")
