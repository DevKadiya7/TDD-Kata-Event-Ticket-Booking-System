import pytest
from fastapi.testclient import TestClient

from tests.support import create_test_client


def test_health(db_session):
    client = create_test_client(db_session)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_successful_registration(db_session):
    client = create_test_client(db_session)

    response = client.post(
        "/api/auth/register",
        json={
            "name": "Dev Kadiya",
            "email": " Dev@Example.com ",
            "password": "SecurePassword123",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["user"]["email"] == "dev@example.com"
    assert body["user"]["role"] == "USER"
    assert "hashed_password" not in body["user"]
    assert "password" not in body["user"]


def test_duplicate_email_returns_conflict(db_session):
    client = create_test_client(db_session)
    payload = {
        "name": "Dev Kadiya",
        "email": "dev@example.com",
        "password": "SecurePassword123",
    }
    assert client.post("/api/auth/register", json=payload).status_code == 201

    response = client.post(
        "/api/auth/register",
        json={**payload, "name": "Other"},
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "email": "dev@example.com", "password": "SecurePassword123"},
        {"name": "Dev", "email": "not-an-email", "password": "SecurePassword123"},
        {"name": "Dev", "email": "dev@example.com", "password": ""},
        {"email": "dev@example.com", "password": "SecurePassword123"},
        {"name": "Dev", "password": "SecurePassword123"},
    ],
)
def test_registration_validation_rejected(db_session, payload: dict):
    client = create_test_client(db_session)

    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 422


def test_registration_cannot_escalate_to_admin(db_session):
    client = create_test_client(db_session)

    response = client.post(
        "/api/auth/register",
        json={
            "name": "Dev",
            "email": "dev@example.com",
            "password": "SecurePassword123",
            "role": "ADMIN",
        },
    )

    assert response.status_code == 201
    assert response.json()["user"]["role"] == "USER"


def test_successful_login(db_session):
    client = create_test_client(db_session)
    client.post(
        "/api/auth/register",
        json={
            "name": "Dev",
            "email": "dev@example.com",
            "password": "SecurePassword123",
        },
    )

    response = client.post(
        "/api/auth/login",
        json={"email": " DEV@EXAMPLE.COM ", "password": "SecurePassword123"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == "dev@example.com"
    assert "password" not in body["user"]


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "unknown@example.com", "password": "SecurePassword123"},
        {"email": "dev@example.com", "password": "WrongPassword123"},
    ],
)
def test_login_failures_are_generic(db_session, payload: dict):
    client = create_test_client(db_session)
    client.post(
        "/api/auth/register",
        json={
            "name": "Dev",
            "email": "dev@example.com",
            "password": "SecurePassword123",
        },
    )

    response = client.post("/api/auth/login", json=payload)

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"email": "dev@example.com"},
        {"password": "SecurePassword123"},
        {"email": "not-an-email", "password": "SecurePassword123"},
    ],
)
def test_login_validation_rejected(db_session, payload: dict):
    client: TestClient = create_test_client(db_session)

    response = client.post("/api/auth/login", json=payload)

    assert response.status_code == 422
