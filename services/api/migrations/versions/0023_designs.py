"""The "Heritage Renewed" designers' corner (PRD H3, M1; phase 7, notice #219).

- designs: a designer's piece inspired by a country's traditional dress, shown with the photos of
  an item in the designer's own wardrobe. Only accounts an admin made designers publish one
  (users.account_type, which exists since the baseline); a reviewer approves or rejects it before
  anyone else sees it. One waiting or published design per item, by a partial unique index.
  Removed with the item or the account by ON DELETE CASCADE (run as the table's owner;
  dolab_deleter needs nothing); a deleted reviewer's account leaves the design with no reviewer
  (ON DELETE SET NULL). dolab_app reads, adds and reviews designs, and deletes one when its
  designer withdraws it: nothing else goes with the row (the photos are the item's), so it is not
  a deletion the ledger records.
"""
import sqlalchemy as sa
from alembic import op

revision = "0023_designs"
down_revision = "0022_market_country"
branch_labels = None
depends_on = None

S = "dolab"
ID = sa.String(36)
COUNTRY = "length(country) = 2 AND country = upper(country)"


def upgrade() -> None:
    op.create_table(
        "designs",
        sa.Column("id", ID, nullable=False),
        sa.Column("designer_id", ID, nullable=False),
        sa.Column("item_id", ID, nullable=False),
        sa.Column("title", sa.String(80), nullable=False),
        sa.Column("description", sa.String(1000), nullable=True),
        sa.Column("country", sa.String(2), nullable=False),
        sa.Column("dress_key", sa.String(40), nullable=True),
        sa.Column("review_status", sa.String(10), nullable=False),
        sa.Column("reject_reason", sa.String(200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reviewer_id", ID, nullable=True),
        sa.ForeignKeyConstraint(["designer_id"], [f"{S}.users.id"], ondelete="CASCADE",
                                name="fk_designs_designer_id_users"),
        sa.ForeignKeyConstraint(["item_id"], [f"{S}.items.id"], ondelete="CASCADE",
                                name="fk_designs_item_id_items"),
        sa.ForeignKeyConstraint(["reviewer_id"], [f"{S}.users.id"], ondelete="SET NULL",
                                name="fk_designs_reviewer_id_users"),
        sa.CheckConstraint(COUNTRY, name="ck_designs_country"),
        sa.CheckConstraint("review_status IN ('waiting', 'published', 'rejected')", name="ck_designs_review_status"),
        sa.PrimaryKeyConstraint("id", name="pk_designs"),
        schema=S,
    )
    op.create_index("ix_designs_designer_id", "designs", ["designer_id"], schema=S)
    op.create_index("ix_designs_item_id", "designs", ["item_id"], schema=S)
    op.create_index("ix_designs_reviewer_id", "designs", ["reviewer_id"], schema=S)
    op.create_index("ix_designs_status_reviewed", "designs", ["review_status", "reviewed_at"], schema=S)
    op.create_index("ix_designs_country_status_reviewed", "designs", ["country", "review_status", "reviewed_at"],
                    schema=S)
    op.create_index("uq_designs_active_item", "designs", ["item_id"], unique=True, schema=S,
                    postgresql_where=sa.text("review_status IN ('waiting', 'published')"))
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE dolab.designs TO dolab_app")


def downgrade() -> None:
    # The designs go; the accounts made designers stay designers (account_type is older).
    op.drop_table("designs", schema=S)
