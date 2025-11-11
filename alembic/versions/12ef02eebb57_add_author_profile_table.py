"""add author profile table

Revision ID: 12ef02eebb57
Revises: 
Create Date: 2025-11-11 23:44:58.295902

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '12ef02eebb57'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "author_profiles",
        sa.Column("author_id", sa.Integer(), nullable=False),
        sa.Column("bio", sa.Text(), nullable=True),
        sa.Column("website", sa.String(length=200), nullable=True),
        sa.Column("joined_date", sa.Date(), nullable=True),
        sa.ForeignKeyConstraint(
            ["author_id"],
            ["authors.author_id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("author_id"),
        sa.UniqueConstraint("author_id"),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("author_profiles")
