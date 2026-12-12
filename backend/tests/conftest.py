import os
from collections.abc import Generator

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture(scope="session", autouse=True)
def isolated_test_database() -> Generator[None, None, None]:
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.fail(
            "TEST_DATABASE_URL is required; run PostgreSQL test infrastructure and set it before tests"
        )
    if "127.0.0.1" not in database_url and "localhost" not in database_url:
        pytest.fail("TEST_DATABASE_URL must point to an isolated local PostgreSQL test database")

    engine = create_engine(database_url, pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        yield
    finally:
        engine.dispose()


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    from app.db.session import engine

    testing_session = sessionmaker(bind=engine, expire_on_commit=False)
    session = testing_session()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture(autouse=True)
def clean_database(db_session: Session) -> Generator[None, None, None]:
    from app.models.user import User

    db_session.query(User).delete()
    db_session.commit()
    yield
    db_session.rollback()
    db_session.query(User).delete()
    db_session.commit()
