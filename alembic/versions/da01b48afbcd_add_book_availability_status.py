"""add book availability status

Revision ID: da01b48afbcd
Revises: 12ef02eebb57
Create Date: 2025-11-11 23:46:27.578430

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'da01b48afbcd'
down_revision: Union[str, Sequence[str], None] = '12ef02eebb57'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "books",
        sa.Column(
            "availability_status",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'available'"),
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("books", "availability_status")
