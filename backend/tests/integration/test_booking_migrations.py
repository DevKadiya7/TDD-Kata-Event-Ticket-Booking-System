from pathlib import Path

from sqlalchemy import Numeric, inspect

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

EVENT_REVISION = "20261212_0002"


def alembic_config(db_session) -> Config:
    backend_dir = Path(__file__).resolve().parents[2]
    config = Config(str(backend_dir / "alembic.ini"))
    config.set_main_option("script_location", str(backend_dir / "alembic"))
    config.attributes["connection"] = db_session.connection()
    return config


def booking_revision(config: Config) -> str:
    script = ScriptDirectory.from_config(config)
    revision = next(
        (
            revision
            for revision in script.walk_revisions()
            if revision.down_revision == EVENT_REVISION
        ),
        None,
    )
    assert revision is not None, "A Booking migration must follow the Event migration"
    return revision.revision


def test_booking_migration_upgrade_creates_bookings_table(db_session):
    config = alembic_config(db_session)
    revision = booking_revision(config)
    command.upgrade(config, revision)

    assert "bookings" in inspect(db_session.connection()).get_table_names()


def test_booking_migration_has_required_columns_and_types(db_session):
    config = alembic_config(db_session)
    command.upgrade(config, booking_revision(config))
    inspector = inspect(db_session.connection())
    columns = {column["name"]: column for column in inspector.get_columns("bookings")}

    assert set(columns) == {
        "id",
        "user_id",
        "event_id",
        "tickets",
        "total_price",
        "status",
        "booked_at",
        "cancelled_at",
    }
    assert isinstance(columns["total_price"]["type"], Numeric)
    assert columns["total_price"]["type"].precision == 10
    assert columns["total_price"]["type"].scale == 2
    assert columns["booked_at"]["type"].timezone is True
    assert columns["cancelled_at"]["type"].timezone is True
    assert columns["cancelled_at"]["nullable"] is True
    assert all(columns[name]["nullable"] is False for name in set(columns) - {"cancelled_at"})


def test_booking_migration_creates_user_and_event_foreign_keys(db_session):
    config = alembic_config(db_session)
    command.upgrade(config, booking_revision(config))
    foreign_keys = inspect(db_session.connection()).get_foreign_keys("bookings")

    assert {
        (
            foreign_key["constrained_columns"][0],
            foreign_key["referred_table"],
            foreign_key["referred_columns"][0],
        )
        for foreign_key in foreign_keys
    } == {
        ("user_id", "users", "id"),
        ("event_id", "events", "id"),
    }


def test_booking_migration_creates_indexes_without_user_event_uniqueness(db_session):
    config = alembic_config(db_session)
    command.upgrade(config, booking_revision(config))
    inspector = inspect(db_session.connection())
    indexes = inspector.get_indexes("bookings")
    indexed_columns = {column for index in indexes for column in index["column_names"]}

    assert {"user_id", "event_id"} <= indexed_columns
    assert not any(
        index["unique"] and set(index["column_names"]) == {"user_id", "event_id"}
        for index in indexes
    )


def test_booking_migration_creates_check_constraints_and_valid_status_enum(db_session):
    config = alembic_config(db_session)
    command.upgrade(config, booking_revision(config))
    inspector = inspect(db_session.connection())
    checks = inspector.get_check_constraints("bookings")
    check_names = {check["name"] for check in checks}

    assert {
        "ck_bookings_tickets_positive",
        "ck_bookings_total_price_non_negative",
    } <= check_names
    enum_names = {enum["name"] for enum in inspector.get_enums()}
    assert "booking_status" in enum_names


def test_booking_migration_downgrade_preserves_user_and_event_tables(db_session):
    config = alembic_config(db_session)
    revision = booking_revision(config)
    command.upgrade(config, revision)
    tables = set(inspect(db_session.connection()).get_table_names())
    assert {"users", "events", "bookings"} <= tables

    command.downgrade(config, EVENT_REVISION)
    tables = set(inspect(db_session.connection()).get_table_names())
    assert {"users", "events"} <= tables
    assert "bookings" not in tables

    command.upgrade(config, revision)
    tables = set(inspect(db_session.connection()).get_table_names())
    assert {"users", "events", "bookings"} <= tables
