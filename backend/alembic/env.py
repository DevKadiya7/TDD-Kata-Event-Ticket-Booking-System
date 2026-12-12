import os
from logging.config import fileConfig

from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url

import app.models  # noqa: F401
from alembic import context
from app.db.base import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _database_url() -> URL:
    environment = os.getenv("ENVIRONMENT", "development").lower()
    variable = "TEST_DATABASE_URL" if environment == "test" else "DATABASE_URL"
    value = os.getenv(variable)
    if not value:
        raise RuntimeError(f"{variable} must be configured for Alembic")
    return make_url(value)


def run_migrations_offline() -> None:
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connection = config.attributes.get("connection")
    if connection is not None:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()
        return

    engine = create_engine(_database_url(), pool_pre_ping=True)
    try:
        with engine.connect() as migration_connection:
            context.configure(
                connection=migration_connection,
                target_metadata=target_metadata,
                compare_type=True,
            )
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
