from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture
def client():
    original_activities = deepcopy(activities)
    with TestClient(app) as test_client:
        yield test_client
    activities.clear()
    activities.update(original_activities)


def test_list_activities(client):
    response = client.get("/activities")

    assert response.status_code == 200
    assert set(response.json()) == set(activities)
    assert response.json()["Chess Club"]["participants"] == activities["Chess Club"]["participants"]


def test_signup_adds_participant(client):
    activity = "Chess Club"
    email = "new-student@example.edu"

    response = client.post(f"/activities/{activity}/signup", params={"email": email})

    assert response.status_code == 200
    assert email in client.get("/activities").json()[activity]["participants"]


def test_signup_rejects_duplicate_participant(client):
    activity = "Chess Club"
    email = activities[activity]["participants"][0]

    response = client.post(f"/activities/{activity}/signup", params={"email": email})

    assert response.status_code == 400
    assert response.json()["detail"] == "Student is already signed up"
    assert activities[activity]["participants"].count(email) == 1


def test_unregister_removes_participant(client):
    activity = "Chess Club"
    email = activities[activity]["participants"][0]

    response = client.delete(f"/activities/{activity}/signup", params={"email": email})

    assert response.status_code == 200
    assert email not in client.get("/activities").json()[activity]["participants"]


def test_unregister_rejects_missing_participant(client):
    response = client.delete(
        "/activities/Chess Club/signup", params={"email": "absent@example.edu"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up"


@pytest.mark.parametrize("method", ["POST", "DELETE"])
def test_signup_route_rejects_unknown_activity(client, method):
    response = client.request(
        method, "/activities/Unknown Club/signup", params={"email": "student@example.edu"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"
