"""The market works in the country each person is in (phase 4e; notice #173; Ali, 2026-12-15:
"the country the app's user is in").

- users.country: an ISO 3166-1 alpha-2 code the person chooses once and can change, empty until
  then. A setting like locale and timezone (app.account_settings): versioned and synced.
- listings.country: the seller's country when the listing was made. Search shows a person only
  listings in their own country, and only people there may write about or order one. Listings
  made before this migration have none, and nobody finds them in search; the market was closed
  until now, so the trial has none.

dolab_app already has every right on both tables; no other role reads these columns.
"""
import sqlalchemy as sa
from alembic import op

revision = "0022_market_country"
down_revision = "0021_market_ratings_reports"
branch_labels = None
depends_on = None

S = "dolab"
COUNTRY = "length(country) = 2 AND country = upper(country)"


def upgrade() -> None:
    op.add_column("users", sa.Column("country", sa.String(2), nullable=True), schema=S)
    op.create_check_constraint("ck_users_country", "users", COUNTRY, schema=S)
    op.add_column("listings", sa.Column("country", sa.String(2), nullable=True), schema=S)
    op.create_check_constraint("ck_listings_country", "listings", COUNTRY, schema=S)
    op.create_index("ix_listings_country_published", "listings", ["country", "review_status", "published_at"],
                    schema=S)


def downgrade() -> None:
    # The market goes back to one list for every country; the countries chosen are lost.
    op.drop_index("ix_listings_country_published", table_name="listings", schema=S)
    op.drop_constraint("ck_listings_country", "listings", type_="check", schema=S)
    op.drop_column("listings", "country", schema=S)
    op.drop_constraint("ck_users_country", "users", type_="check", schema=S)
    op.drop_column("users", "country", schema=S)
