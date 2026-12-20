"""add alert log

Revision ID: e82da04dbf2a
Revises: 0ec4c1e2ba8a
Create Date: 2026-12-20 12:05:30.598436

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e82da04dbf2a'
down_revision: Union[str, Sequence[str], None] = '0ec4c1e2ba8a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "alert_log",
        sa.Column("endpoint", sa.String(256), primary_key=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("alert_log")