from datetime import timedelta

from tests.support import create_test_client, require_production_module


def test_protected_me_accepts_valid_token(db_session):
    require_production_module("app.core.security")
    client = create_test_client(db_session)
    register = client.post(
        "/api/auth/register",
        json={
            "name": "Dev",
            "email": "me@example.com",
            "password": "SecurePassword123",
        },
    )
    user_id = register.json()["user"]["id"]
    login = client.post(
        "/api/auth/login",
        json={"email": "me@example.com", "password": "SecurePassword123"},
    )

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == user_id


def test_missing_token_is_401(db_session):
    client = create_test_client(db_session)

    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_malformed_token_is_401(db_session):
    client = create_test_client(db_session)

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer not-a-jwt"},
    )

    assert response.status_code == 401


def test_expired_token_is_401(db_session):
    security = require_production_module("app.core.security")
    client = create_test_client(db_session)
    register = client.post(
        "/api/auth/register",
        json={
            "name": "Dev",
            "email": "expired@example.com",
            "password": "SecurePassword123",
        },
    )
    user_id = register.json()["user"]["id"]
    token = security.create_access_token(
        user_id,
        expires_delta=timedelta(seconds=-1),
    )

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_deleted_user_token_is_401(db_session):
    user_module = require_production_module("app.models.user")
    client = create_test_client(db_session)
    register = client.post(
        "/api/auth/register",
        json={
            "name": "Dev",
            "email": "deleted@example.com",
            "password": "SecurePassword123",
        },
    )
    user_id = register.json()["user"]["id"]
    login = client.post(
        "/api/auth/login",
        json={"email": "deleted@example.com", "password": "SecurePassword123"},
    )
    db_session.query(user_module.User).filter_by(id=user_id).delete()
    db_session.commit()

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )

    assert response.status_code == 401
