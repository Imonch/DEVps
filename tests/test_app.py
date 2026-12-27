import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine

from app.database import get_session
from app.main import app


@pytest.fixture
def client(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path}/test.db")
    SQLModel.metadata.create_all(engine)

    def test_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = test_session
    yield TestClient(app)
    app.dependency_overrides.clear()


def new_incident(client, title="Website is down"):
    return client.post("/incidents", json={"title": title, "severity": "critical"})


def test_health_and_ready(client):
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200


def test_create_incident(client):
    response = new_incident(client)
    assert response.status_code == 201
    assert response.json()["status"] == "open"


def test_invalid_severity_is_rejected(client):
    response = client.post(
        "/incidents", json={"title": "Slow API", "severity": "banana"}
    )
    assert response.status_code == 422


def test_filter_by_status(client):
    first = new_incident(client, "Database is slow").json()
    new_incident(client, "Login is failing")
    client.post(f"/incidents/{first['id']}/resolve")

    open_incidents = client.get("/incidents?status=open").json()
    assert [i["title"] for i in open_incidents] == ["Login is failing"]


def test_cannot_resolve_twice(client):
    incident_id = new_incident(client).json()["id"]
    assert client.post(f"/incidents/{incident_id}/resolve").status_code == 200
    assert client.post(f"/incidents/{incident_id}/resolve").status_code == 409


def test_missing_incident_returns_404(client):
    assert client.post("/incidents/999/resolve").status_code == 404
