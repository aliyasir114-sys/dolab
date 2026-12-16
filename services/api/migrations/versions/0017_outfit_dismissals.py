"""Outfits turned down in the stylist (PRD S5; phase 3, docs/proposals/phase-3-stylist.md;
notice #155).

- outfit_dismissals (user_id, signature, dismissed_on): an outfit the person turned down, named
  by a hash of its items' ids, never by the items. Not suggested again for 30 days. Removed with
  the account by ON DELETE CASCADE (run as the table's owner; dolab_deleter needs nothing).
  dolab_app may read, add and remove rows, never change them: turning one down again replaces
  the row.
"""
import sqlalchemy as sa
from alembic import op

revision = "0017_outfit_dismissals"
down_revision = "0016_unworn_days"
branch_labels = None
depends_on = None

S = "dolab"


def upgrade() -> None:
    op.create_table(
        "outfit_dismissals",
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("signature", sa.String(64), nullable=False),
        sa.Column("dismissed_on", sa.Date(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], [f"{S}.users.id"], ondelete="CASCADE",
                                name="fk_outfit_dismissals_user_id_users"),
        sa.PrimaryKeyConstraint("user_id", "signature", name="pk_outfit_dismissals"),
        schema=S,
    )
    op.execute("GRANT SELECT, INSERT, DELETE ON TABLE dolab.outfit_dismissals TO dolab_app")


def downgrade() -> None:
    # Only which suggestions to leave out for a while; dropping them loses no wardrobe data.
    op.drop_table("outfit_dismissals", schema=S)
