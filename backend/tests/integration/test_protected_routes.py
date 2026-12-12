from datetime import timedelta

from fastapi.testclient import TestClient

from app.core.security import create_access_token
from app.main import app


def test_protected_me_accepts_valid_token():
    client = TestClient(app)
    register = client.post("/api/auth/register", json={"name": "Dev", "email": "me@example.com", "password": "SecurePassword123"})
    user_id = register.json()["user"]["id"]
    login = client.post("/api/auth/login", json={"email": "me@example.com", "password": "SecurePassword123"})

    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {login.json()['access_token']}"})

    assert response.status_code == 200
    assert response.json()["id"] == user_id


def test_missing_token_is_401():
    response = TestClient(app).get("/api/auth/me")

    assert response.status_code == 401


def test_malformed_token_is_401():
    response = TestClient(app).get("/api/auth/me", headers={"Authorization": "Bearer not-a-jwt"})

    assert response.status_code == 401


def test_expired_token_is_401(db_session):
    client = TestClient(app)
    register = client.post("/api/auth/register", json={"name": "Dev", "email": "expired@example.com", "password": "SecurePassword123"})
    user_id = register.json()["user"]["id"]
    token = create_access_token(user_id, expires_delta=timedelta(seconds=-1))

    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401


def test_deleted_user_token_is_401(db_session):
    from app.models.user import User

    client = TestClient(app)
    register = client.post("/api/auth/register", json={"name": "Dev", "email": "deleted@example.com", "password": "SecurePassword123"})
    user_id = register.json()["user"]["id"]
    login = client.post("/api/auth/login", json={"email": "deleted@example.com", "password": "SecurePassword123"})
    db_session.query(User).filter(User.id == user_id).delete()
    db_session.commit()

    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {login.json()['access_token']}"})

    assert response.status_code == 401
