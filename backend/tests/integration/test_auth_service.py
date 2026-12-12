import pytest
from sqlalchemy.exc import IntegrityError

from tests.support import require_production_module


def test_registration_always_uses_user_role(db_session):
    service_class = require_production_module("app.services.auth_service").AuthService
    service = service_class(db_session)

    user = service.register(
        name="Dev Kadiya",
        email=" User@Example.COM ",
        password="SecurePassword123",
        role="ADMIN",
    )

    assert user.role.value == "USER"


def test_duplicate_email_is_rejected(db_session):
    service_class = require_production_module("app.services.auth_service").AuthService
    service = service_class(db_session)
    service.register("Dev Kadiya", "dev@example.com", "SecurePassword123")

    with pytest.raises((ValueError, IntegrityError)):
        service.register("Another User", "DEV@example.com", "SecurePassword123")


def test_password_is_hashed_before_persistence(db_session):
    service_class = require_production_module("app.services.auth_service").AuthService
    service = service_class(db_session)

    user = service.register("Dev Kadiya", "dev@example.com", "SecurePassword123")

    assert user.hashed_password != "SecurePassword123"
    assert user.hashed_password.startswith("$2")


def test_login_rejects_unknown_email(db_session):
    service_class = require_production_module("app.services.auth_service").AuthService
    service = service_class(db_session)

    with pytest.raises((ValueError, LookupError)):
        service.login("unknown@example.com", "SecurePassword123")


def test_login_rejects_incorrect_password(db_session):
    service_class = require_production_module("app.services.auth_service").AuthService
    service = service_class(db_session)
    service.register("Dev Kadiya", "dev@example.com", "SecurePassword123")

    with pytest.raises((ValueError, LookupError)):
        service.login("dev@example.com", "WrongPassword123")
