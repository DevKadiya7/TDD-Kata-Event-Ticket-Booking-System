from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect


def alembic_config() -> Config:
    backend_dir = Path(__file__).resolve().parents[2]
    config = Config(str(backend_dir / "alembic.ini"))
    config.set_main_option("script_location", str(backend_dir / "alembic"))
    return config


def test_migration_upgrade_creates_users_table(db_session):
    config = alembic_config()
    command.upgrade(config, "head")

    tables = inspect(db_session.get_bind()).get_table_names()

    assert "users" in tables


def test_migration_downgrade_and_upgrade(db_session):
    config = alembic_config()
    command.upgrade(config, "head")
    command.downgrade(config, "base")

    assert "users" not in inspect(db_session.get_bind()).get_table_names()

    command.upgrade(config, "head")
    assert "users" in inspect(db_session.get_bind()).get_table_names()
