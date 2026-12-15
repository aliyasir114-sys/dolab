"""Conversations between a buyer and a seller about a listing (M6; phase 4d,
docs/proposals/phase-4-market.md; notice #166).

- conversations: one per listing and buyer, with the listing's title when it started. Removed
  with either account by ON DELETE CASCADE (run as the table's owner; dolab_deleter needs
  nothing); the listing's removal only empties listing_id (ON DELETE SET NULL), so the
  conversation still reads. dolab_app reads, adds and updates them (message count, read marks);
  it never deletes one.
- conversation_messages: text messages, numbered in their conversation, never changed. Removed
  with the conversation or the sender's account.
"""
import sqlalchemy as sa
from alembic import op

revision = "0019_market_conversations"
down_revision = "0018_market_listings"
branch_labels = None
depends_on = None

S = "dolab"
ID = sa.String(36)


def upgrade() -> None:
    op.create_table(
        "conversations",
        sa.Column("id", ID, nullable=False),
        sa.Column("listing_id", ID, nullable=True),
        sa.Column("buyer_id", ID, nullable=False),
        sa.Column("seller_id", ID, nullable=False),
        sa.Column("title", sa.String(80), nullable=False),
        sa.Column("message_count", sa.Integer(), nullable=False),
        sa.Column("buyer_read", sa.Integer(), nullable=False),
        sa.Column("seller_read", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_message_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["listing_id"], [f"{S}.listings.id"], ondelete="SET NULL",
                                name="fk_conversations_listing_id_listings"),
        sa.ForeignKeyConstraint(["buyer_id"], [f"{S}.users.id"], ondelete="CASCADE",
                                name="fk_conversations_buyer_id_users"),
        sa.ForeignKeyConstraint(["seller_id"], [f"{S}.users.id"], ondelete="CASCADE",
                                name="fk_conversations_seller_id_users"),
        sa.PrimaryKeyConstraint("id", name="pk_conversations"),
        sa.UniqueConstraint("listing_id", "buyer_id", name="uq_conversations_listing_buyer"),
        schema=S,
    )
    op.create_index("ix_conversations_listing_id", "conversations", ["listing_id"], schema=S)
    op.create_index("ix_conversations_buyer_id", "conversations", ["buyer_id"], schema=S)
    op.create_index("ix_conversations_seller_id", "conversations", ["seller_id"], schema=S)
    op.create_table(
        "conversation_messages",
        sa.Column("id", ID, nullable=False),
        sa.Column("conversation_id", ID, nullable=False),
        sa.Column("sender_id", ID, nullable=False),
        sa.Column("n", sa.Integer(), nullable=False),
        sa.Column("body", sa.String(1000), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["conversation_id"], [f"{S}.conversations.id"], ondelete="CASCADE",
                                name="fk_conversation_messages_conversation_id_conversations"),
        sa.ForeignKeyConstraint(["sender_id"], [f"{S}.users.id"], ondelete="CASCADE",
                                name="fk_conversation_messages_sender_id_users"),
        sa.PrimaryKeyConstraint("id", name="pk_conversation_messages"),
        sa.UniqueConstraint("conversation_id", "n", name="uq_conversation_messages_n"),
        schema=S,
    )
    op.create_index("ix_conversation_messages_sender_created", "conversation_messages", ["sender_id", "created_at"],
                    schema=S)
    op.execute("GRANT SELECT, INSERT, UPDATE ON TABLE dolab.conversations TO dolab_app")
    op.execute("GRANT SELECT, INSERT ON TABLE dolab.conversation_messages TO dolab_app")


def downgrade() -> None:
    op.drop_table("conversation_messages", schema=S)
    op.drop_table("conversations", schema=S)
