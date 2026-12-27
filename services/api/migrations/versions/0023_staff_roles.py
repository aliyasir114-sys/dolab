"""The DOLAB team: roles an admin gives from the admin panel (notice #206; Ali, 2026-12-27: "agents
who can be added to supervise, review and follow up", a human team inside DOLAB).

- staff_roles: one row per account and role. market_reviewer reviews listings and reports,
  reports_follower decides reports only, heritage_reviewer will review the heritage section.
  dolab_app adds and removes them (an admin, from the panel); it never changes one. Removed with
  the account by ON DELETE CASCADE; a deleted admin leaves granted_by empty (ON DELETE SET NULL).
- Admins are not here: they stay in DOLAB_ADMINS, so no role from the panel makes an admin.

No other role gets any right on the table.
"""
import sqlalchemy as sa
from alembic import op

revision = "0023_staff_roles"
down_revision = "0022_market_country"
branch_labels = None
depends_on = None

S = "dolab"
ID = sa.String(36)


def upgrade() -> None:
    op.create_table(
        "staff_roles",
        sa.Column("user_id", ID, nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("granted_by", ID, nullable=True),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], [f"{S}.users.id"], ondelete="CASCADE",
                                name="fk_staff_roles_user_id_users"),
        sa.ForeignKeyConstraint(["granted_by"], [f"{S}.users.id"], ondelete="SET NULL",
                                name="fk_staff_roles_granted_by_users"),
        sa.PrimaryKeyConstraint("user_id", "role", name="pk_staff_roles"),
        sa.CheckConstraint("role IN ('market_reviewer', 'reports_follower', 'heritage_reviewer')",
                           name="ck_staff_roles_role"),
        schema=S,
    )
    op.create_index("ix_staff_roles_granted_by", "staff_roles", ["granted_by"], schema=S)
    op.execute("GRANT SELECT, INSERT, DELETE ON TABLE dolab.staff_roles TO dolab_app")


def downgrade() -> None:
    # The roles given from the panel are lost; DOLAB_ADMINS and DOLAB_MARKET_REVIEWERS still work.
    op.drop_table("staff_roles", schema=S)
