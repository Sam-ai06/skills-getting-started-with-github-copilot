import pytest
from fastapi.testclient import TestClient

import src.app as app_module


@pytest.fixture
def client(monkeypatch):
    test_activities = {
        "Art Club": {
            "description": "A test activity",
            "schedule": "Mondays",
            "max_participants": 10,
            "participants": ["existing@example.com"],
        },
        "Empty Club": {
            "description": "An activity without participants",
            "schedule": "Fridays",
            "max_participants": 5,
            "participants": [],
        },
    }
    monkeypatch.setattr(app_module, "activities", test_activities)

    with TestClient(app_module.app) as test_client:
        yield test_client


def test_root_redirects_to_web_app(client):
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities_returns_activity_data(client):
    response = client.get("/activities")

    assert response.status_code == 200
    activities = response.json()
    assert activities["Art Club"]["participants"] == ["existing@example.com"]
    assert activities["Empty Club"]["participants"] == []


def test_signup_adds_participant(client):
    response = client.post(
        "/activities/Empty Club/signup",
        params={"email": "new@example.com"},
    )

    assert response.status_code == 200
    assert response.json() == {"message": "Signed up new@example.com for Empty Club"}
    assert "new@example.com" in client.get("/activities").json()["Empty Club"]["participants"]


def test_signup_rejects_duplicate_participant(client):
    response = client.post(
        "/activities/Art Club/signup",
        params={"email": "existing@example.com"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Student already signed up for this activity"


def test_signup_rejects_unknown_activity(client):
    response = client.post(
        "/activities/Unknown Club/signup",
        params={"email": "new@example.com"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_removes_participant(client):
    response = client.delete(
        "/activities/Art Club/participants",
        params={"email": "existing@example.com"},
    )

    assert response.status_code == 200
    assert response.json() == {"message": "Removed existing@example.com from Art Club"}
    assert client.get("/activities").json()["Art Club"]["participants"] == []


def test_unregister_rejects_missing_participant(client):
    response = client.delete(
        "/activities/Art Club/participants",
        params={"email": "missing@example.com"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"


def test_unregister_rejects_unknown_activity(client):
    response = client.delete(
        "/activities/Unknown Club/participants",
        params={"email": "existing@example.com"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"
