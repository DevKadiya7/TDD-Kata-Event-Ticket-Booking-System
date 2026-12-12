from fastapi import APIRouter, Depends
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.support import create_test_client, require_production_module


def admin_test_client(db_session: Session) -> TestClient:
    client = create_test_client(db_session)
    role_module = require_production_module("app.models.user")
    dependency_module = require_production_module("app.api.dependencies")
    router = APIRouter()
    admin_requirement = dependency_module.require_role(role_module.Role.ADMIN)

    @router.get(
        "/test/admin",
        dependencies=[Depends(admin_requirement)],
    )
    def admin_test_route():
        return {"authorized": True}

    if not any(getattr(route, "path", None) == "/test/admin" for route in client.app.routes):
        client.app.include_router(router)
    return client


def register(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Test User",
            "email": email,
            "password": "SecurePassword123",
        },
    )
    assert response.status_code == 201
    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "SecurePassword123"},
    )
    assert login.status_code == 200
    return login.json()["access_token"]


def test_missing_authentication_returns_401(db_session):
    client = admin_test_client(db_session)

    response = client.get("/test/admin")

    assert response.status_code == 401


def test_user_cannot_access_admin_test_route(db_session):
    client = admin_test_client(db_session)
    token = register(client, "user@example.com")

    response = client.get(
        "/test/admin",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_admin_can_access_admin_test_route(db_session):
    user_module = require_production_module("app.models.user")
    client = admin_test_client(db_session)
    token = register(client, "admin@example.com")
    user = db_session.query(user_module.User).filter_by(email="admin@example.com").one()
    user.role = user_module.Role.ADMIN
    db_session.commit()

    response = client.get(
        "/test/admin",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["authorized"] is True


def test_frontend_role_field_cannot_change_authorization(db_session):
    client = admin_test_client(db_session)
    response = client.post(
        "/api/auth/register",
        json={
            "name": "User",
            "email": "safe@example.com",
            "password": "SecurePassword123",
            "role": "ADMIN",
        },
    )

    assert response.status_code == 201
    token = client.post(
        "/api/auth/login",
        json={"email": "safe@example.com", "password": "SecurePassword123"},
    ).json()["access_token"]
    protected = client.get(
        "/test/admin",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert protected.status_code == 403
