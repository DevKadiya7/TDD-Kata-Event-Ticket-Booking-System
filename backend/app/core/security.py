import bcrypt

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
