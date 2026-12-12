from fastapi import APIRouter, Depends
from fastapi.testclient import TestClient

from app.api.dependencies import get_current_user, require_role
from app.main import app
from app.models.user import Role

router = APIRouter()


@router.get("/test/admin")
def admin_test_route(user=Depends(require_role(Role.ADMIN))):
    return {"id": str(user.id), "role": user.role.value}


app.include_router(router)


def register(client: TestClient, email: str) -> str:
    response = client.post("/api/auth/register", json={"name": "Test User", "email": email, "password": "SecurePassword123"})
    assert response.status_code == 201
    login = client.post("/api/auth/login", json={"email": email, "password": "SecurePassword123"})
    assert login.status_code == 200
    return login.json()["access_token"]


def test_missing_authentication_returns_401():
    client = TestClient(app)

    response = client.get("/test/admin")

    assert response.status_code == 401


def test_user_cannot_access_admin_test_route():
    client = TestClient(app)
    token = register(client, "user@example.com")

    response = client.get("/test/admin", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 403


def test_admin_can_access_admin_test_route(db_session):
    from app.models.user import User

    client = TestClient(app)
    token = register(client, "admin@example.com")
    user = db_session.query(User).filter(User.email == "admin@example.com").one()
    user.role = Role.ADMIN
    db_session.commit()

    response = client.get("/test/admin", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json()["role"] == "ADMIN"


def test_frontend_role_field_cannot_change_authorization():
    client = TestClient(app)
    response = client.post("/api/auth/register", json={"name": "User", "email": "safe@example.com", "password": "SecurePassword123", "role": "ADMIN"})

    assert response.status_code == 201
    token = client.post("/api/auth/login", json={"email": "safe@example.com", "password": "SecurePassword123"}).json()["access_token"]
    protected = client.get("/test/admin", headers={"Authorization": f"Bearer {token}"})

    assert protected.status_code == 403
