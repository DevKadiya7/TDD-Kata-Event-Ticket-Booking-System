from tests.support import create_test_client


def test_complete_register_login_me_workflow(db_session):
    client = create_test_client(db_session)
    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Workflow User",
            "email": "workflow@example.com",
            "password": "SecurePassword123",
        },
    )

    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={"email": "workflow@example.com", "password": "SecurePassword123"},
    )

    assert login.status_code == 200
    token = login.json()["access_token"]
    protected = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert protected.status_code == 200
    assert protected.json()["email"] == "workflow@example.com"


def test_duplicate_registration_does_not_replace_existing_user(db_session):
    client = create_test_client(db_session)
    first = client.post(
        "/api/auth/register",
        json={
            "name": "Original",
            "email": "workflow2@example.com",
            "password": "SecurePassword123",
        },
    )
    second = client.post(
        "/api/auth/register",
        json={
            "name": "Replacement",
            "email": "WORKFLOW2@EXAMPLE.COM",
            "password": "DifferentPass123",
        },
    )

    assert first.status_code == 201
    assert second.status_code == 409

    login = client.post(
        "/api/auth/login",
        json={"email": "workflow2@example.com", "password": "SecurePassword123"},
    )
    assert login.status_code == 200


def test_login_password_is_not_returned(db_session):
    client = create_test_client(db_session)
    client.post(
        "/api/auth/register",
        json={
            "name": "Dev",
            "email": "safe-account@example.com",
            "password": "SecurePassword123",
        },
    )

    response = client.post(
        "/api/auth/login",
        json={"email": "safe-account@example.com", "password": "SecurePassword123"},
    )

    assert "password" not in response.text
    assert "hashed_password" not in response.text
