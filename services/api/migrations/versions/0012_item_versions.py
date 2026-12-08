"""Item versions and the fields each write changed (plan 4.8.1; docs/proposals/step-d-sync-contract.md,
request D1; notice #100).

- items.version: raised by every write that changes a field a client edits, starting from 1 (also
  for the items that exist). The API shows it with the restore generation (app.item_version).
- item_field_changes (item_id, version, field, changed_at): which fields each write changed, names
  only. The foreign key deletes the rows with their item (ON DELETE CASCADE), so dolab.apply_deletion,
  the reconciliation and the restore remove them without being changed: PostgreSQL runs the
  cascade as the table's owner, and dolab_deleter needs no privilege on the table.
- dolab_app may read and add rows, never change or delete them.
- The downgrade refuses once any item has been changed under a version (as 0008 does for the
  profile): dropping the counters would hand the same versions out again.
"""
import sqlalchemy as sa
from alembic import op

revision = "0012_item_versions"
down_revision = "0011_stuck_profile_intents"
branch_labels = None
depends_on = None

S = "dolab"


def upgrade() -> None:
    op.add_column("items", sa.Column("version", sa.BigInteger(), server_default="1", nullable=False), schema=S)
    op.create_table(
        "item_field_changes",
        sa.Column("item_id", sa.String(36), nullable=False),
        sa.Column("version", sa.BigInteger(), nullable=False),
        sa.Column("field", sa.String(40), nullable=False),
        sa.Column("changed_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["item_id"], [f"{S}.items.id"], ondelete="CASCADE",
                                name="fk_item_field_changes_item_id_items"),
        sa.PrimaryKeyConstraint("item_id", "version", "field", name="pk_item_field_changes"),
        schema=S,
    )
    op.execute("GRANT SELECT, INSERT ON TABLE dolab.item_field_changes TO dolab_app")


class VersionsInUse(RuntimeError):
    """The downgrade would drop item versions already handed out."""


def downgrade() -> None:
    op.execute("LOCK TABLE dolab.items, dolab.item_field_changes IN ACCESS EXCLUSIVE MODE")
    changed = op.get_bind().execute(sa.text("SELECT count(*) FROM dolab.items WHERE version > 1")).scalar()
    if changed:
        raise VersionsInUse(
            f"refusing to downgrade 0012: {changed} items were changed under a version. Dropping the "
            "counters would hand the same versions out again after an upgrade. Fix forward instead.")
    op.drop_table("item_field_changes", schema=S)
    op.drop_column("items", "version", schema=S)
