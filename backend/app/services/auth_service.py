from sqlalchemy.orm import Session

from app.core.exceptions import DuplicateEmailError, InvalidCredentialsError
from app.core.security import hash_password, validate_password, verify_password
from app.models.user import User
from app.repositories.user_repository import UserRepository


class AuthService:
    def __init__(self, session: Session) -> None:
        self._users = UserRepository(session)

    def register(
        self,
        name: str,
        email: str,
        password: str,
        role: str | None = None,
    ) -> User:
        normalized_name = name.strip()
        if not normalized_name:
            raise ValueError("Name must not be empty")

        normalized_email = email.strip().lower()
        validate_password(password)
        if self._users.get_by_email(normalized_email) is not None:
            raise DuplicateEmailError("An account with this email already exists")

        # Public registration never applies the caller-supplied role.
        del role
        return self._users.create(
            name=normalized_name,
            email=normalized_email,
            hashed_password=hash_password(password),
        )

    def login(self, email: str, password: str) -> User:
        normalized_email = email.strip().lower()
        user = self._users.get_by_email(normalized_email)
        if user is None or not verify_password(password, user.hashed_password):
            raise InvalidCredentialsError("Invalid email or password")
        return user
