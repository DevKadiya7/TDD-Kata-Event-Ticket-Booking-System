from datetime import timedelta

import pytest
from jose import jwt
from jose.exceptions import JWTError

from tests.support import require_production_module


def test_valid_access_token_contains_subject_and_expiration():
    security = require_production_module("app.core.security")
    token = security.create_access_token(
        "550e8400-e29b-41d4-a716-446655440000",
        expires_delta=timedelta(minutes=5),
    )

    payload = jwt.decode(token, "test-secret-key-with-sufficient-length", algorithms=["HS256"])

    assert payload["sub"] == "550e8400-e29b-41d4-a716-446655440000"
    assert payload["exp"] > payload["iat"]


def test_valid_token_decodes():
    security = require_production_module("app.core.security")
    token = security.create_access_token("550e8400-e29b-41d4-a716-446655440000")

    payload = security.decode_access_token(token)

    assert payload["sub"] == "550e8400-e29b-41d4-a716-446655440000"


def test_expired_token_is_rejected():
    security = require_production_module("app.core.security")
    token = security.create_access_token(
        "550e8400-e29b-41d4-a716-446655440000",
        expires_delta=timedelta(seconds=-1),
    )

    with pytest.raises(JWTError):
        security.decode_access_token(token)


def test_invalid_signature_is_rejected():
    security = require_production_module("app.core.security")
    token = jwt.encode(
        {"sub": "550e8400-e29b-41d4-a716-446655440000", "exp": 4102444800},
        "wrong-secret",
        algorithm="HS256",
    )

    with pytest.raises(JWTError):
        security.decode_access_token(token)


def test_malformed_token_is_rejected():
    security = require_production_module("app.core.security")
    with pytest.raises(JWTError):
        security.decode_access_token("not-a-jwt")


@pytest.mark.parametrize("missing_claim", ["sub", "exp"])
def test_required_claims_are_required(missing_claim: str):
    security = require_production_module("app.core.security")
    payload = {"sub": "550e8400-e29b-41d4-a716-446655440000", "exp": 4102444800}
    payload.pop(missing_claim)
    token = jwt.encode(payload, "test-secret-key-with-sufficient-length", algorithm="HS256")

    with pytest.raises(JWTError):
        security.decode_access_token(token)


def test_unexpected_jwt_algorithm_is_rejected():
    security = require_production_module("app.core.security")
    token = jwt.encode(
        {"sub": "550e8400-e29b-41d4-a716-446655440000", "exp": 4102444800},
        "test-secret-key-with-sufficient-length",
        algorithm="HS384",
    )

    with pytest.raises(JWTError):
        security.decode_access_token(token)


def test_password_is_not_in_jwt_payload():
    security = require_production_module("app.core.security")
    token = security.create_access_token("550e8400-e29b-41d4-a716-446655440000")

    payload = jwt.decode(token, "test-secret-key-with-sufficient-length", algorithms=["HS256"])

    assert "password" not in payload
    assert "hashed_password" not in payload
