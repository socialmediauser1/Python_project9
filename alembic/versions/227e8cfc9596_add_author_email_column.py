"""add author email column

Revision ID: 227e8cfc9596
Revises: da01b48afbcd
Create Date: 2025-11-12 00:40:43.019241

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '227e8cfc9596'
down_revision: Union[str, Sequence[str], None] = 'da01b48afbcd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("authors") as batch_op:
        batch_op.add_column(sa.Column("email", sa.String(length=120), nullable=True))

    op.execute(
        """
        UPDATE authors
        SET email = 'legacy_author_' || author_id || '@library.local'
        WHERE email IS NULL
        """
    )

    with op.batch_alter_table("authors") as batch_op:
        batch_op.create_unique_constraint("uq_authors_email", ["email"])


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("authors") as batch_op:
        batch_op.drop_constraint("uq_authors_email", type_="unique")
        batch_op.drop_column("email")
