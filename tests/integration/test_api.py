from fastapi.testclient import TestClient
from apps.api.app.main import app
from apps.api.app.api import routes

class DummyTask:
    id = "task-123"

def test_health_endpoint():
    client = TestClient(app)
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["ok"] is True

def test_enqueue_run_endpoint(monkeypatch):
    client = TestClient(app)
    monkeypatch.setattr(routes.run_source_task, "apply_async", lambda args: DummyTask())
    response = client.post("/api/v1/sources/test-source/run")
    assert response.status_code == 200
    assert response.json()["enqueued"] is True
    assert response.json()["task_id"] == "task-123"

def test_replay_dead_letter_endpoint(monkeypatch):
    client = TestClient(app)
    monkeypatch.setattr(routes.replay_dead_letter_task, "apply_async", lambda args: DummyTask())
    response = client.post('/api/v1/dead-letter/dlq-1/replay')
    assert response.status_code == 200
    assert response.json()['dead_letter_id'] == 'dlq-1'


def test_scheduler_fanout_endpoint(monkeypatch):
    client = TestClient(app)
    monkeypatch.setattr(routes.fanout_due_sources_task, 'apply_async', lambda: DummyTask())
    response = client.post('/api/v1/scheduler/fanout-now')
    assert response.status_code == 200
    assert response.json()['enqueued'] is True


def test_task_status_endpoint(monkeypatch):
    client = TestClient(app)

    class DummyResult:
        status = "SUCCESS"
        result = {"ok": True}
        def ready(self):
            return True
        def successful(self):
            return True

    monkeypatch.setattr(routes, "AsyncResult", lambda task_id, app=None: DummyResult())
    response = client.get('/api/v1/tasks/task-123')
    assert response.status_code == 200
    assert response.json()['status'] == 'SUCCESS'
    assert response.json()['ready'] is True
