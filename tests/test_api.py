from fastapi.testclient import TestClient
from src.main import app


def _clean_db():
    from src.main import _connect

    with _connect() as conn:
        conn.execute("delete from records")


def test_health():
    # TestClient must be entered as a context manager so the app lifespan
    # (schema init) actually runs — without it the records table never exists.
    with TestClient(app) as client:
        r = client.get("/api/health")
        assert r.status_code == 200
        assert r.json()["ok"] is True


def test_ingest_and_ask():
    _clean_db()
    with TestClient(app) as client:
        client.post(
            "/api/ingest",
            json={
                "title": "Manual",
                "text": "FastAPI supports Python APIs and automatic documentation for backend services.",
            },
        )
        data = client.post(
            "/api/ask", json={"question": "What supports Python APIs?"}
        ).json()
        assert data["citations"]


def test_no_wildcard_cors():
    """No CORS middleware: responses must not carry permissive CORS headers."""
    with TestClient(app) as client:
        r = client.get("/api/health", headers={"Origin": "https://evil.example"})
        assert "access-control-allow-origin" not in r.headers


def test_ingest_rejects_oversized_text():
    with TestClient(app) as client:
        r = client.post("/api/ingest", json={"title": "big", "text": "x" * 200_001})
        assert r.status_code == 422


def test_ask_rejects_oversized_question():
    with TestClient(app) as client:
        r = client.post("/api/ask", json={"question": "x" * 5_001})
        assert r.status_code == 422