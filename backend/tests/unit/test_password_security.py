import pytest

from app.core.security import hash_password, verify_password


def test_hash_password_returns_bcrypt_hash_and_not_plaintext():
    password = "SecurePassword123"
    hashed = hash_password(password)

    assert hashed != password
    assert hashed.startswith("$2")


def test_same_password_uses_salted_hashes():
    password = "SecurePassword123"

    assert hash_password(password) != hash_password(password)


def test_correct_password_verifies():
    hashed = hash_password("SecurePassword123")

    assert verify_password("SecurePassword123", hashed) is True


def test_incorrect_password_does_not_verify():
    hashed = hash_password("SecurePassword123")

    assert verify_password("WrongPassword123", hashed) is False


@pytest.mark.parametrize("password", ["", "short1A", "a" * 73])
def test_password_policy_rejects_invalid_lengths(password: str):
    from app.core.security import validate_password

    with pytest.raises(ValueError):
        validate_password(password)


@pytest.mark.parametrize("password", ["a" * 72, "ValidPass123", "Valid_Pass-123"])
def test_password_policy_accepts_bcrypt_compatible_passwords(password: str):
    from app.core.security import validate_password

    validate_password(password)
