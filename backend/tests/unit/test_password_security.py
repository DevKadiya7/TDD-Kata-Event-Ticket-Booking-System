import pytest

from tests.support import require_production_module


def test_hash_password_returns_bcrypt_hash_and_not_plaintext():
    security = require_production_module("app.core.security")
    password = "SecurePassword123"
    hashed = security.hash_password(password)

    assert hashed != password
    assert hashed.startswith("$2")


def test_same_password_uses_salted_hashes():
    security = require_production_module("app.core.security")
    password = "SecurePassword123"

    assert security.hash_password(password) != security.hash_password(password)


def test_correct_password_verifies():
    security = require_production_module("app.core.security")
    hashed = security.hash_password("SecurePassword123")

    assert security.verify_password("SecurePassword123", hashed) is True


def test_incorrect_password_does_not_verify():
    security = require_production_module("app.core.security")
    hashed = security.hash_password("SecurePassword123")

    assert security.verify_password("WrongPassword123", hashed) is False


@pytest.mark.parametrize("password", ["", "short1A", "a" * 73])
def test_password_policy_rejects_invalid_lengths(password: str):
    security = require_production_module("app.core.security")

    with pytest.raises(ValueError):
        security.validate_password(password)


@pytest.mark.parametrize("password", ["a" * 72, "ValidPass123", "Valid_Pass-123"])
def test_password_policy_accepts_bcrypt_compatible_passwords(password: str):
    security = require_production_module("app.core.security")

    security.validate_password(password)
