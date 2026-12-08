from alembic import op
import sqlalchemy as sa
revision="0001_initial";down_revision=None;branch_labels=None;depends_on=None
def upgrade():
 op.create_table("users",sa.Column("id",sa.Integer,primary_key=True),sa.Column("name",sa.String(100),nullable=False),sa.Column("email",sa.String(255),nullable=False),sa.Column("password_hash",sa.String(255),nullable=False),sa.Column("role",sa.String(20),server_default="customer",nullable=False))
 op.create_index("ix_users_email","users",["email"],unique=True)
 op.create_table("slots",sa.Column("id",sa.Integer,primary_key=True),sa.Column("starts_at",sa.DateTime(timezone=True),nullable=False),sa.Column("ends_at",sa.DateTime(timezone=True),nullable=False),sa.Column("service_name",sa.String(120),nullable=False),sa.Column("active",sa.Boolean,server_default=sa.true(),nullable=False),sa.Column("created_by",sa.Integer,sa.ForeignKey("users.id"),nullable=False))
 op.create_index("ix_slots_starts_at","slots",["starts_at"])
 op.create_table("bookings",sa.Column("id",sa.Integer,primary_key=True),sa.Column("user_id",sa.Integer,sa.ForeignKey("users.id"),nullable=False),sa.Column("slot_id",sa.Integer,sa.ForeignKey("slots.id"),nullable=False),sa.Column("status",sa.String(20),nullable=False),sa.Column("notes",sa.Text),sa.Column("created_at",sa.DateTime(timezone=True),nullable=False),sa.UniqueConstraint("slot_id",name="uq_booking_slot"))
 op.create_index("ix_bookings_user_id","bookings",["user_id"])
def downgrade():
 op.drop_table("bookings");op.drop_index("ix_slots_starts_at",table_name="slots");op.drop_table("slots");op.drop_index("ix_users_email",table_name="users");op.drop_table("users")
