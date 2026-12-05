"""drop age fields from community posts

Revision ID: d4e6f8a0b2c3
Revises: c1d3e5f7a9b2
Create Date: 2026-12-05 18:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd4e6f8a0b2c3'
down_revision: Union[str, Sequence[str], None] = 'c1d3e5f7a9b2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_column('community_posts', 'age_min')
    op.drop_column('community_posts', 'age_max')


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column('community_posts', sa.Column('age_min', sa.Integer(), nullable=True))
    op.add_column('community_posts', sa.Column('age_max', sa.Integer(), nullable=True))
