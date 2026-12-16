"""After how many days an item not worn shows as unworn (PRD W10; phase 2, part 2f; notice #148).

- users.unworn_days: a whole number of days from 0 to 365, 60 for every account, new or not.
  0 turns the list of unworn items off. A setting like locale and timezone: it has the settings'
  version and comes in the sync (app.account_settings). dolab_app already has every right on
  users; no other role reads it.
"""
import sqlalchemy as sa
from alembic import op

revision = "0016_unworn_days"
down_revision = "0015_idempotency_keys"
branch_labels = None
depends_on = None

S = "dolab"


def upgrade() -> None:
    op.add_column("users", sa.Column("unworn_days", sa.Integer(), nullable=False, server_default="60"), schema=S)
    op.create_check_constraint("ck_users_unworn_days", "users", "unworn_days BETWEEN 0 AND 365", schema=S)


def downgrade() -> None:
    # Only a preference is lost: the list of unworn items goes back to not existing.
    op.drop_constraint("ck_users_unworn_days", "users", type_="check", schema=S)
    op.drop_column("users", "unworn_days", schema=S)
