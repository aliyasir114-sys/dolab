"""Orders on market listings, with no payment in the app (M6; phase 4d,
docs/proposals/phase-4-market.md; notice #166).

- orders: a buyer's request to buy a listing, with the listing's title, price and currency when it
  was made. requested, accepted, declined, cancelled or completed. One open (requested or
  accepted) order per listing and buyer, by a partial unique index. Removed with either account
  by ON DELETE CASCADE (run as the table's owner; dolab_deleter needs nothing); the listing's
  removal only empties listing_id (ON DELETE SET NULL). dolab_app reads, adds and moves orders
  through their steps; it never deletes one.

Items gain the status `sold` and listings the steps `reserved` and `sold`; both columns are plain
strings, so no schema change is needed for them.
"""
import sqlalchemy as sa
from alembic import op

revision = "0020_market_orders"
down_revision = "0019_market_conversations"
branch_labels = None
depends_on = None

S = "dolab"
ID = sa.String(36)


def upgrade() -> None:
    op.create_table(
        "orders",
        sa.Column("id", ID, nullable=False),
        sa.Column("listing_id", ID, nullable=True),
        sa.Column("buyer_id", ID, nullable=False),
        sa.Column("seller_id", ID, nullable=False),
        sa.Column("title", sa.String(80), nullable=False),
        sa.Column("price", sa.Numeric(12, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("note", sa.String(300), nullable=True),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("cancelled_by", sa.String(6), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["listing_id"], [f"{S}.listings.id"], ondelete="SET NULL",
                                name="fk_orders_listing_id_listings"),
        sa.ForeignKeyConstraint(["buyer_id"], [f"{S}.users.id"], ondelete="CASCADE", name="fk_orders_buyer_id_users"),
        sa.ForeignKeyConstraint(["seller_id"], [f"{S}.users.id"], ondelete="CASCADE",
                                name="fk_orders_seller_id_users"),
        sa.PrimaryKeyConstraint("id", name="pk_orders"),
        schema=S,
    )
    op.create_index("ix_orders_listing_id", "orders", ["listing_id"], schema=S)
    op.create_index("ix_orders_buyer_id", "orders", ["buyer_id"], schema=S)
    op.create_index("ix_orders_seller_id", "orders", ["seller_id"], schema=S)
    op.create_index("uq_orders_open_listing_buyer", "orders", ["listing_id", "buyer_id"], unique=True, schema=S,
                    postgresql_where=sa.text("status IN ('requested', 'accepted')"))
    op.execute("GRANT SELECT, INSERT, UPDATE ON TABLE dolab.orders TO dolab_app")


def downgrade() -> None:
    op.drop_table("orders", schema=S)
