"""add user profile fields

Revision ID: 0002
Revises: 0001
Create Date: 2026-08-04

"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("target_roles", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("target_locations", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("target_skills", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("min_experience_years", sa.Integer(), nullable=True))
    op.add_column(
        "users", sa.Column("remote_only", sa.Boolean(), nullable=False, server_default=sa.false())
    )


def downgrade() -> None:
    op.drop_column("users", "remote_only")
    op.drop_column("users", "min_experience_years")
    op.drop_column("users", "target_skills")
    op.drop_column("users", "target_locations")
    op.drop_column("users", "target_roles")
