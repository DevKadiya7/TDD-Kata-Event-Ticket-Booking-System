import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import DuplicateEmailError
from app.models.user import Role, User


class UserRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_email(self, email: str) -> User | None:
        statement = select(User).where(User.email == email)
        return self._session.scalar(statement)

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return self._session.get(User, user_id)

    def create(
        self,
        *,
        name: str,
        email: str,
        hashed_password: str,
    ) -> User:
        user = User(
            name=name,
            email=email,
            hashed_password=hashed_password,
            role=Role.USER,
        )
        self._session.add(user)
        try:
            self._session.commit()
            self._session.refresh(user)
        except IntegrityError as error:
            self._session.rollback()
            diagnostic = getattr(error.orig, "diag", None)
            constraint_name = getattr(diagnostic, "constraint_name", None)
            if constraint_name in {"uq_users_email", "ix_users_email_lower_unique"}:
                raise DuplicateEmailError(
                    "An account with this email already exists"
                ) from error
            raise
        return user
