"""Safely add unit_ticket_price, cancelled_tickets, and total_seats on existing DBs.

Revision ID: 0002_unit_price_and_total_seats
Revises: 0001_initial
Create Date: 2026-12-13
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_unit_price_and_total_seats"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    # 1. Bookings: cancelled_tickets
    booking_cols = {col["name"]: col for col in inspector.get_columns("bookings")}
    booking_checks = {ck["name"] for ck in inspector.get_check_constraints("bookings")}

    if "cancelled_tickets" not in booking_cols:
        op.add_column(
            "bookings",
            sa.Column("cancelled_tickets", sa.Integer(), server_default="0", nullable=False),
        )
    if "ck_booking_cancelled_tickets_range" not in booking_checks:
        op.create_check_constraint(
            "ck_booking_cancelled_tickets_range",
            "bookings",
            "cancelled_tickets >= 0 AND cancelled_tickets <= tickets",
        )

    # 2. Bookings: unit_ticket_price (safe backfill without inventing unrecoverable prices)
    if "unit_ticket_price" not in booking_cols:
        op.add_column(
            "bookings",
            sa.Column("unit_ticket_price", sa.Numeric(precision=10, scale=2), nullable=True),
        )
        op.execute(
            sa.text(
                """
                UPDATE bookings
                SET unit_ticket_price = ROUND(total_price / (tickets - cancelled_tickets), 2)
                WHERE unit_ticket_price IS NULL
                  AND (tickets - cancelled_tickets) > 0
                  AND total_price IS NOT NULL
                """
            )
        )
        null_count = conn.execute(
            sa.text("SELECT COUNT(*) FROM bookings WHERE unit_ticket_price IS NULL")
        ).scalar_one()
        if null_count == 0:
            op.alter_column("bookings", "unit_ticket_price", nullable=False)
    elif booking_cols["unit_ticket_price"].get("nullable", False):
        op.execute(
            sa.text(
                """
                UPDATE bookings
                SET unit_ticket_price = ROUND(total_price / (tickets - cancelled_tickets), 2)
                WHERE unit_ticket_price IS NULL
                  AND (tickets - cancelled_tickets) > 0
                  AND total_price IS NOT NULL
                """
            )
        )
        null_count = conn.execute(
            sa.text("SELECT COUNT(*) FROM bookings WHERE unit_ticket_price IS NULL")
        ).scalar_one()
        if null_count == 0:
            op.alter_column("bookings", "unit_ticket_price", nullable=False)

    if "ck_booking_unit_price_nonnegative" not in booking_checks:
        op.create_check_constraint(
            "ck_booking_unit_price_nonnegative",
            "bookings",
            "unit_ticket_price >= 0",
        )

    # 3. Events: total_seats
    event_cols = {col["name"]: col for col in inspector.get_columns("events")}
    event_checks = {ck["name"] for ck in inspector.get_check_constraints("events")}
    event_indexes = {ix["name"] for ix in inspector.get_indexes("events")}

    if "total_seats" not in event_cols:
        op.add_column("events", sa.Column("total_seats", sa.Integer(), nullable=True))
        op.execute(
            sa.text(
                """
                UPDATE events
                SET total_seats = seats_available + COALESCE(
                    (
                        SELECT SUM(bookings.tickets - bookings.cancelled_tickets)
                        FROM bookings
                        WHERE bookings.event_id = events.id
                    ),
                    0
                )
                WHERE total_seats IS NULL
                """
            )
        )
        op.alter_column("events", "total_seats", nullable=False)

    if "ck_event_total_seats_nonnegative" not in event_checks:
        op.create_check_constraint(
            "ck_event_total_seats_nonnegative",
            "events",
            "total_seats >= 0",
        )
    if "ck_event_seats_within_total" not in event_checks:
        op.create_check_constraint(
            "ck_event_seats_within_total",
            "events",
            "seats_available <= total_seats",
        )
    if "ix_events_ticket_price" not in event_indexes:
        op.create_index("ix_events_ticket_price", "events", ["ticket_price"], unique=False)


def downgrade() -> None:
    # Non-destructive downgrade: keeps historical columns/data intact unless explicitly dropped.
    pass
