from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_healthz():
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_items():
    r = client.get("/items")
    assert r.status_code == 200
    assert len(r.json()) == 3
