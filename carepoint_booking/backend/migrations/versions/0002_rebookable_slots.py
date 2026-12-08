"""Allow cancelled slots to be booked again; add integrity checks and cancelled_at.

The original UNIQUE(slot_id) on bookings meant a slot could never be booked again
after its booking was cancelled. It is replaced by a partial unique index that
only covers confirmed bookings.
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_rebookable_slots"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("bookings") as batch:
        batch.drop_constraint("uq_booking_slot", type_="unique")
        batch.add_column(sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True))
        batch.create_check_constraint("ck_bookings_status", "status IN ('confirmed', 'cancelled')")
    op.create_index(
        "uq_bookings_active_slot",
        "bookings",
        ["slot_id"],
        unique=True,
        postgresql_where=sa.text("status = 'confirmed'"),
        sqlite_where=sa.text("status = 'confirmed'"),
    )
    with op.batch_alter_table("users") as batch:
        batch.create_check_constraint("ck_users_role", "role IN ('customer', 'admin')")
    with op.batch_alter_table("slots") as batch:
        batch.create_check_constraint("ck_slots_time_order", "ends_at > starts_at")


def downgrade():
    with op.batch_alter_table("slots") as batch:
        batch.drop_constraint("ck_slots_time_order", type_="check")
    with op.batch_alter_table("users") as batch:
        batch.drop_constraint("ck_users_role", type_="check")
    op.drop_index("uq_bookings_active_slot", table_name="bookings")
    with op.batch_alter_table("bookings") as batch:
        batch.drop_constraint("ck_bookings_status", type_="check")
        batch.drop_column("cancelled_at")
        batch.create_unique_constraint("uq_booking_slot", ["slot_id"])
