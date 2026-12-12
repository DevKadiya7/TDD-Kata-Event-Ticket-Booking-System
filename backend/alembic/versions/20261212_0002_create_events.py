"""Create events table.

Revision ID: 20261212_0002
Revises: 20261212_0001
Create Date: 2026-12-12

"""
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "20261212_0002"
down_revision = "20261212_0001"
branch_labels = None
depends_on = None


event_category = sa.Enum(
    "CONCERT",
    "CONFERENCE",
    "SPORTS",
    "THEATRE",
    "OTHER",
    name="event_category",
)


def upgrade() -> None:
    op.create_table(
        "events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("event_code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("venue", sa.String(length=255), nullable=False),
        sa.Column("category", event_category, nullable=False),
        sa.Column("event_datetime", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ticket_price", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("total_seats", sa.Integer(), nullable=False),
        sa.Column("available_seats", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "name ~ '[^[:space:]]'",
            name="ck_events_name_non_blank",
        ),
        sa.CheckConstraint(
            "venue ~ '[^[:space:]]'",
            name="ck_events_venue_non_blank",
        ),
        sa.CheckConstraint(
            "ticket_price >= 0",
            name="ck_events_ticket_price_non_negative",
        ),
        sa.CheckConstraint(
            "total_seats > 0",
            name="ck_events_total_seats_positive",
        ),
        sa.CheckConstraint(
            "available_seats >= 0 AND available_seats <= total_seats",
            name="ck_events_available_seats_range",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_events_event_code", "events", ["event_code"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_events_event_code", table_name="events")
    op.drop_table("events")
    event_category.drop(op.get_bind(), checkfirst=True)
