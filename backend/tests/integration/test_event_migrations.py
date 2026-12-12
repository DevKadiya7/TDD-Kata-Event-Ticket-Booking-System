from pathlib import Path

from sqlalchemy import Numeric, inspect

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

AUTH_REVISION = "20261212_0001"


def alembic_config(db_session) -> Config:
    backend_dir = Path(__file__).resolve().parents[2]
    config = Config(str(backend_dir / "alembic.ini"))
    config.set_main_option("script_location", str(backend_dir / "alembic"))
    config.attributes["connection"] = db_session.connection()
    return config


def event_revision(config: Config) -> str:
    script = ScriptDirectory.from_config(config)
    revision = next(
        (
            revision
            for revision in script.walk_revisions()
            if revision.down_revision == AUTH_REVISION
        ),
        None,
    )
    assert revision is not None, "An Event migration must follow the users migration"
    return revision.revision


def test_event_migration_upgrade_creates_events_table(db_session):
    config = alembic_config(db_session)
    command.upgrade(config, "head")

    assert "events" in inspect(db_session.connection()).get_table_names()


def test_event_migration_has_required_columns_and_types(db_session):
    config = alembic_config(db_session)
    command.upgrade(config, "head")
    inspector = inspect(db_session.connection())
    assert "events" in inspector.get_table_names()

    columns = {column["name"]: column for column in inspector.get_columns("events")}
    assert set(columns) == {
        "id",
        "event_code",
        "name",
        "venue",
        "category",
        "event_datetime",
        "ticket_price",
        "total_seats",
        "available_seats",
        "created_at",
        "updated_at",
    }
    assert isinstance(columns["ticket_price"]["type"], Numeric)
    assert columns["ticket_price"]["type"].precision == 10
    assert columns["ticket_price"]["type"].scale == 2
    assert columns["event_datetime"]["type"].timezone is True
    assert columns["created_at"]["type"].timezone is True
    assert columns["updated_at"]["type"].timezone is True
    assert all(columns[name]["nullable"] is False for name in columns)


def test_event_code_has_unique_constraint_and_index(db_session):
    config = alembic_config(db_session)
    command.upgrade(config, "head")
    inspector = inspect(db_session.connection())
    assert "events" in inspector.get_table_names()

    unique_constraints = inspector.get_unique_constraints("events")
    indexes = inspector.get_indexes("events")
    assert any(
        constraint["column_names"] == ["event_code"]
        for constraint in unique_constraints
    ) or any(
        index["column_names"] == ["event_code"] and index["unique"]
        for index in indexes
    )
    assert any(index["column_names"] == ["event_code"] for index in indexes)


def test_event_migration_creates_check_constraints(db_session):
    config = alembic_config(db_session)
    command.upgrade(config, "head")
    inspector = inspect(db_session.connection())
    assert "events" in inspector.get_table_names()

    checks = inspector.get_check_constraints("events")
    check_names = {check["name"] for check in checks}
    assert {
        "ck_events_name_non_blank",
        "ck_events_venue_non_blank",
        "ck_events_ticket_price_non_negative",
        "ck_events_total_seats_positive",
        "ck_events_available_seats_range",
    } <= check_names


def test_event_migration_is_chained_after_users_migration(db_session):
    config = alembic_config(db_session)
    migration_id = event_revision(config)
    revision = ScriptDirectory.from_config(config).get_revision(migration_id)

    assert revision.down_revision == AUTH_REVISION


def test_event_migration_downgrade_preserves_authentication_table(db_session):
    config = alembic_config(db_session)
    command.upgrade(config, "head")
    tables = inspect(db_session.connection()).get_table_names()
    assert "users" in tables
    assert "events" in tables

    command.downgrade(config, AUTH_REVISION)
    tables = inspect(db_session.connection()).get_table_names()
    assert "users" in tables
    assert "events" not in tables

    command.upgrade(config, "head")
    tables = inspect(db_session.connection()).get_table_names()
    assert {"users", "events"} <= set(tables)
