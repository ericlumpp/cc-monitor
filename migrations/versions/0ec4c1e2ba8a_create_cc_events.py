"""create cc_events

Revision ID: 0ec4c1e2ba8a
Revises: 
Create Date: 2026-12-06 14:16:31.670457

"""
from sqlalchemy.dialects import postgresql
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


    # revision identifiers, used by Alembic.
revision: str = '0ec4c1e2ba8a'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.create_table(
        "cc_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("canvas_id", sa.String(64), nullable=False),
        sa.Column("step_id", sa.String(64), nullable=False),
        sa.Column("user_id", sa.String(64), nullable=False),
        sa.Column("endpoint", sa.String(256), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_cc_events_endpoint_time", "cc_events",
                    ["endpoint", "occurred_at"])


def downgrade() -> None:
    op.drop_index("ix_cc_events_endpoint_time", table_name="cc_events")
    op.drop_table("cc_events")

