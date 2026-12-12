from pathlib import Path

from sqlalchemy import inspect

from alembic import command
from alembic.config import Config


def alembic_config(db_session) -> Config:
    backend_dir = Path(__file__).resolve().parents[2]
    config_path = backend_dir / "alembic.ini"
    assert config_path.is_file(), "Alembic configuration is not implemented yet"
    config = Config(str(config_path))
    config.set_main_option("script_location", str(backend_dir / "alembic"))
    config.attributes["connection"] = db_session.connection()
    return config


def test_migration_upgrade_creates_users_table(db_session):
    config = alembic_config(db_session)
    command.upgrade(config, "head")

    tables = inspect(db_session.connection()).get_table_names()

    assert "users" in tables


def test_migration_downgrade_and_upgrade(db_session):
    config = alembic_config(db_session)
    command.upgrade(config, "head")
    command.downgrade(config, "base")

    assert "users" not in inspect(db_session.connection()).get_table_names()

    command.upgrade(config, "head")
    assert "users" in inspect(db_session.connection()).get_table_names()
