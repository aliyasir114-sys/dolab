"""Writes a client may send again (plan 4.8.2; docs/proposals/step-d-sync-contract.md, request D3;
notice #100).

- idempotency_keys (user_id, key, request_hash, status_code, response_body, created_at): the key
  a client sent with a write, a hash of the request, and the answer, saved in the write's own
  transaction. Kept 24 hours: the API drops a user's expired keys with their next keyed write.
  Removed with the account by ON DELETE CASCADE (run as the table's owner; dolab_deleter needs
  nothing). dolab_app may read, add and remove rows, never change them.
"""
import sqlalchemy as sa
from alembic import op

revision = "0015_idempotency_keys"
down_revision = "0014_settings_and_purge"
branch_labels = None
depends_on = None

S = "dolab"


def upgrade() -> None:
    op.create_table(
        "idempotency_keys",
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("key", sa.String(36), nullable=False),
        sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("status_code", sa.Integer(), nullable=False),
        sa.Column("response_body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], [f"{S}.users.id"], ondelete="CASCADE",
                                name="fk_idempotency_keys_user_id_users"),
        sa.PrimaryKeyConstraint("user_id", "key", name="pk_idempotency_keys"),
        schema=S,
    )
    op.execute("GRANT SELECT, INSERT, DELETE ON TABLE dolab.idempotency_keys TO dolab_app")


def downgrade() -> None:
    # The keys only protect writes made in the last 24 hours; dropping them loses no data. A
    # client that sends a write again after the downgrade may have it done twice.
    op.drop_table("idempotency_keys", schema=S)
