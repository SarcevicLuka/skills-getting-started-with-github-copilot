from copy import deepcopy
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture
def activities_state():
    original_activities = deepcopy(activities)
    try:
        yield activities
    finally:
        activities.clear()
        activities.update(original_activities)


@pytest.fixture
def client(activities_state):
    with TestClient(app) as test_client:
        yield test_client


def test_get_activities_returns_activity_details_and_participants(client):
    # Arrange
    activity_name = "Chess Club"

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    activity = response.json()[activity_name]
    assert activity["description"]
    assert activity["schedule"]
    assert isinstance(activity["participants"], list)


def test_signup_adds_participant(client, activities_state):
    # Arrange
    activity_name = "Chess Club"
    email = "new.student@mergington.edu"
    initial_participants = deepcopy(activities_state[activity_name]["participants"])

    # Act
    response = client.post(
        f"/activities/{quote(activity_name, safe='')}/signup",
        params={"email": email},
    )
    activities_response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {email} for {activity_name}"}
    participants = activities_response.json()[activity_name]["participants"]
    assert participants == [*initial_participants, email]


def test_signup_rejects_duplicate_participant(client, activities_state):
    # Arrange
    activity_name = "Chess Club"
    participants_before = deepcopy(activities_state[activity_name]["participants"])
    email = participants_before[0]

    # Act
    response = client.post(
        f"/activities/{quote(activity_name, safe='')}/signup",
        params={"email": email},
    )
    activities_response = client.get("/activities")

    # Assert
    assert response.status_code == 400
    assert response.json()["detail"] == "Student is already signed up for this activity"
    assert activities_response.json()[activity_name]["participants"] == participants_before


def test_signup_rejects_unknown_activity(client):
    # Arrange
    activity_name = "Unknown Activity"
    email = "new.student@mergington.edu"

    # Act
    response = client.post(
        f"/activities/{quote(activity_name, safe='')}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_removes_participant(client, activities_state):
    # Arrange
    activity_name = "Chess Club"
    email = activities_state[activity_name]["participants"][0]

    # Act
    response = client.delete(
        f"/activities/{quote(activity_name, safe='')}/participants",
        params={"email": email},
    )
    activities_response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Unregistered {email} from {activity_name}"}
    assert email not in activities_response.json()[activity_name]["participants"]


def test_unregister_rejects_missing_participant(client, activities_state):
    # Arrange
    activity_name = "Chess Club"
    email = "not.signed.up@mergington.edu"
    participants_before = deepcopy(activities_state[activity_name]["participants"])

    # Act
    response = client.delete(
        f"/activities/{quote(activity_name, safe='')}/participants",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"
    assert activities_state[activity_name]["participants"] == participants_before


def test_unregister_rejects_unknown_activity(client):
    # Arrange
    activity_name = "Unknown Activity"
    email = "student@mergington.edu"

    # Act
    response = client.delete(
        f"/activities/{quote(activity_name, safe='')}/participants",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"
