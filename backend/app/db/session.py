import os
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker


def _database_url() -> str:
    environment = os.getenv("ENVIRONMENT", "development").lower()
    variable = "TEST_DATABASE_URL" if environment == "test" else "DATABASE_URL"
    database_url = os.getenv(variable)
    if not database_url:
        raise RuntimeError(f"{variable} must be configured")
    return database_url


engine = create_engine(_database_url(), pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
