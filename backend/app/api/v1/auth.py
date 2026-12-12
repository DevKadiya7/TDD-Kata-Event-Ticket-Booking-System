from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.exceptions import DuplicateEmailError, InvalidCredentialsError
from app.core.security import create_access_token
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RegistrationRequest,
    RegistrationResponse,
)
from app.schemas.user import UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["authentication"])


@router.get("/me", response_model=UserResponse)
def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.post(
    "/register",
    response_model=RegistrationResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_409_CONFLICT: {"description": "Email is already registered"},
        status.HTTP_422_UNPROCESSABLE_ENTITY: {"description": "Request validation failed"},
    },
)
def register(
    request: RegistrationRequest,
    session: Annotated[Session, Depends(get_db)],
) -> RegistrationResponse:
    try:
        user = AuthService(session).register(
            name=request.name,
            email=str(request.email),
            password=request.password,
        )
    except DuplicateEmailError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        ) from error
    return RegistrationResponse(message="User registered successfully", user=user)


@router.post(
    "/login",
    response_model=LoginResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "Invalid email or password"},
        status.HTTP_422_UNPROCESSABLE_ENTITY: {"description": "Request validation failed"},
    },
)
def login(
    request: LoginRequest,
    session: Annotated[Session, Depends(get_db)],
) -> LoginResponse:
    try:
        user = AuthService(session).login(
            email=str(request.email),
            password=request.password,
        )
    except InvalidCredentialsError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error
    token = create_access_token(str(user.id))
    return LoginResponse(access_token=token, user=UserResponse.model_validate(user))
