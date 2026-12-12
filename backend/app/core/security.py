from datetime import UTC, datetime, timedelta

import bcrypt
from jose import JWTError, jwt

from app.core.config import ALLOWED_JWT_ALGORITHMS, get_settings

MIN_PASSWORD_LENGTH = 8
MAX_BCRYPT_PASSWORD_BYTES = 72


def validate_password(password: str) -> None:
    if not isinstance(password, str):
        raise ValueError("Password must be a string")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters long")

    try:
        encoded_password = password.encode("utf-8")
    except UnicodeEncodeError as error:
        raise ValueError("Password contains invalid Unicode characters") from error

    if len(encoded_password) > MAX_BCRYPT_PASSWORD_BYTES:
        raise ValueError(
            f"Password must not exceed {MAX_BCRYPT_PASSWORD_BYTES} UTF-8 bytes"
        )


def hash_password(password: str) -> str:
    validate_password(password)
    password_bytes = password.encode("utf-8")
    password_hash = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
    return password_hash.decode("ascii")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        validate_password(plain_password)
        if not isinstance(hashed_password, str):
            return False
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("ascii"),
        )
    except (ValueError, UnicodeEncodeError):
        return False


def create_access_token(
    subject: str,
    expires_delta: timedelta | None = None,
) -> str:
    settings = get_settings()
    if settings.jwt_algorithm not in ALLOWED_JWT_ALGORITHMS:
        raise ValueError("Configured JWT algorithm is not allowed")

    issued_at = datetime.now(UTC)
    expires_at = issued_at + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.access_token_expire_minutes)
    )
    claims = {
        "sub": subject,
        "iat": int(issued_at.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    return jwt.encode(
        claims,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str) -> dict[str, object]:
    settings = get_settings()
    if settings.jwt_algorithm not in ALLOWED_JWT_ALGORITHMS:
        raise ValueError("Configured JWT algorithm is not allowed")

    claims = jwt.decode(
        token,
        settings.jwt_secret_key.get_secret_value(),
        algorithms=[settings.jwt_algorithm],
    )
    subject = claims.get("sub")
    if not isinstance(subject, str) or not subject:
        raise JWTError("Token subject is missing or invalid")
    for claim_name in ("exp", "iat"):
        claim_value = claims.get(claim_name)
        if isinstance(claim_value, bool) or not isinstance(claim_value, int | float):
            raise JWTError(f"Token {claim_name} claim is missing or invalid")
    return claims
