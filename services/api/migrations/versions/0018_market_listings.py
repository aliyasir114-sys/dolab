"""The market's listings and their publishing steps (PRD 4.7; phase 4,
docs/proposals/phase-4-market.md; notice #159).

- listings: a wardrobe item offered for sale, its price in the seller's currency and its step in
  the publishing cycle. Removed with the item or the account by ON DELETE CASCADE (run as the
  table's owner; dolab_deleter needs nothing). dolab_app reads, adds and moves listings through
  their steps; it never deletes one, since a withdrawn or rejected listing stays as a record.
- listing_reviews: one row per step (automatic check, content review, seller's confirmation,
  withdrawal), never changed. Removed with the listing; a deleted reviewer's account leaves the
  step with no reviewer (ON DELETE SET NULL).
"""
import sqlalchemy as sa
from alembic import op

revision = "0018_market_listings"
down_revision = "0017_outfit_dismissals"
branch_labels = None
depends_on = None

S = "dolab"
ID = sa.String(36)


def upgrade() -> None:
    op.create_table(
        "listings",
        sa.Column("id", ID, nullable=False),
        sa.Column("seller_id", ID, nullable=False),
        sa.Column("item_id", ID, nullable=True),
        sa.Column("title", sa.String(80), nullable=False),
        sa.Column("description", sa.String(500), nullable=True),
        sa.Column("price", sa.Numeric(12, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("size", sa.String(20), nullable=True),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("type_key", sa.String(20), nullable=False),
        sa.Column("colour_key", sa.String(20), nullable=True),
        sa.Column("review_status", sa.String(20), nullable=False),
        sa.Column("reject_reason", sa.String(200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["seller_id"], [f"{S}.users.id"], ondelete="CASCADE",
                                name="fk_listings_seller_id_users"),
        sa.ForeignKeyConstraint(["item_id"], [f"{S}.items.id"], ondelete="CASCADE",
                                name="fk_listings_item_id_items"),
        sa.PrimaryKeyConstraint("id", name="pk_listings"),
        schema=S,
    )
    op.create_index("ix_listings_seller_id", "listings", ["seller_id"], schema=S)
    op.create_index("ix_listings_item_id", "listings", ["item_id"], schema=S)
    op.create_index("ix_listings_status_published", "listings", ["review_status", "published_at"], schema=S)
    op.create_table(
        "listing_reviews",
        sa.Column("id", ID, nullable=False),
        sa.Column("listing_id", ID, nullable=False),
        sa.Column("step", sa.String(20), nullable=False),
        sa.Column("result", sa.String(10), nullable=False),
        sa.Column("reason", sa.String(200), nullable=True),
        sa.Column("reviewer_id", ID, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["listing_id"], [f"{S}.listings.id"], ondelete="CASCADE",
                                name="fk_listing_reviews_listing_id_listings"),
        sa.ForeignKeyConstraint(["reviewer_id"], [f"{S}.users.id"], ondelete="SET NULL",
                                name="fk_listing_reviews_reviewer_id_users"),
        sa.PrimaryKeyConstraint("id", name="pk_listing_reviews"),
        schema=S,
    )
    op.create_index("ix_listing_reviews_listing_id", "listing_reviews", ["listing_id"], schema=S)
    op.create_index("ix_listing_reviews_reviewer_id", "listing_reviews", ["reviewer_id"], schema=S)
    op.execute("GRANT SELECT, INSERT, UPDATE ON TABLE dolab.listings TO dolab_app")
    op.execute("GRANT SELECT, INSERT ON TABLE dolab.listing_reviews TO dolab_app")


def downgrade() -> None:
    op.drop_table("listing_reviews", schema=S)
    op.drop_table("listings", schema=S)
