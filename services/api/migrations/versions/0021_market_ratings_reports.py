"""Seller ratings and listing reports (M7, X1; phase 4d, docs/proposals/phase-4-market.md;
notice #166).

- seller_ratings: the buyer's rating of the seller after a completed order, 1 to 5 stars and an
  optional comment; one per order. dolab_app adds, changes and deletes them (the buyer may take a
  rating back). Removed with the order or either account by ON DELETE CASCADE.
- listing_reports: a report on a listing, one per account and listing, open until a reviewer
  dismisses or upholds it. dolab_app adds and decides them; it never deletes one. Removed with
  the listing or the reporter's account; a deleted reviewer's account leaves the decision with no
  reviewer (ON DELETE SET NULL).

Listings gain the step `removed`; the column is a plain string, so it needs no schema change.
"""
import sqlalchemy as sa
from alembic import op

revision = "0021_market_ratings_reports"
down_revision = "0020_market_orders"
branch_labels = None
depends_on = None

S = "dolab"
ID = sa.String(36)


def upgrade() -> None:
    op.create_table(
        "seller_ratings",
        sa.Column("id", ID, nullable=False),
        sa.Column("order_id", ID, nullable=False),
        sa.Column("seller_id", ID, nullable=False),
        sa.Column("buyer_id", ID, nullable=False),
        sa.Column("stars", sa.Integer(), nullable=False),
        sa.Column("comment", sa.String(300), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["order_id"], [f"{S}.orders.id"], ondelete="CASCADE",
                                name="fk_seller_ratings_order_id_orders"),
        sa.ForeignKeyConstraint(["seller_id"], [f"{S}.users.id"], ondelete="CASCADE",
                                name="fk_seller_ratings_seller_id_users"),
        sa.ForeignKeyConstraint(["buyer_id"], [f"{S}.users.id"], ondelete="CASCADE",
                                name="fk_seller_ratings_buyer_id_users"),
        sa.PrimaryKeyConstraint("id", name="pk_seller_ratings"),
        sa.UniqueConstraint("order_id", name="uq_seller_ratings_order_id"),
        sa.CheckConstraint("stars BETWEEN 1 AND 5", name="ck_seller_ratings_stars"),
        schema=S,
    )
    op.create_index("ix_seller_ratings_seller_id", "seller_ratings", ["seller_id"], schema=S)
    op.create_index("ix_seller_ratings_buyer_id", "seller_ratings", ["buyer_id"], schema=S)
    op.create_table(
        "listing_reports",
        sa.Column("id", ID, nullable=False),
        sa.Column("listing_id", ID, nullable=False),
        sa.Column("reporter_id", ID, nullable=False),
        sa.Column("reason", sa.String(20), nullable=False),
        sa.Column("details", sa.String(300), nullable=True),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("reviewer_id", ID, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["listing_id"], [f"{S}.listings.id"], ondelete="CASCADE",
                                name="fk_listing_reports_listing_id_listings"),
        sa.ForeignKeyConstraint(["reporter_id"], [f"{S}.users.id"], ondelete="CASCADE",
                                name="fk_listing_reports_reporter_id_users"),
        sa.ForeignKeyConstraint(["reviewer_id"], [f"{S}.users.id"], ondelete="SET NULL",
                                name="fk_listing_reports_reviewer_id_users"),
        sa.PrimaryKeyConstraint("id", name="pk_listing_reports"),
        sa.UniqueConstraint("listing_id", "reporter_id", name="uq_listing_reports_listing_reporter"),
        schema=S,
    )
    op.create_index("ix_listing_reports_reporter_id", "listing_reports", ["reporter_id"], schema=S)
    op.create_index("ix_listing_reports_reviewer_id", "listing_reports", ["reviewer_id"], schema=S)
    op.create_index("ix_listing_reports_status_created", "listing_reports", ["status", "created_at"], schema=S)
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE dolab.seller_ratings TO dolab_app")
    op.execute("GRANT SELECT, INSERT, UPDATE ON TABLE dolab.listing_reports TO dolab_app")


def downgrade() -> None:
    op.drop_table("listing_reports", schema=S)
    op.drop_table("seller_ratings", schema=S)
