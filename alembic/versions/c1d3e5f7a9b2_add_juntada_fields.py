"""add juntada fields to community posts

Revision ID: c1d3e5f7a9b2
Revises: b7d2e4f6a8c1
Create Date: 2026-12-05 18:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c1d3e5f7a9b2'
down_revision: Union[str, Sequence[str], None] = 'b7d2e4f6a8c1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('community_posts', sa.Column('plan', sa.String(length=30), nullable=True))
    op.add_column('community_posts', sa.Column('scheduled_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('community_posts', sa.Column('requirements', sa.Text(), nullable=True))
    op.add_column('community_posts', sa.Column('age_min', sa.Integer(), nullable=True))
    op.add_column('community_posts', sa.Column('age_max', sa.Integer(), nullable=True))
    op.add_column('community_posts', sa.Column('contribution', sa.String(length=200), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('community_posts', 'contribution')
    op.drop_column('community_posts', 'age_max')
    op.drop_column('community_posts', 'age_min')
    op.drop_column('community_posts', 'requirements')
    op.drop_column('community_posts', 'scheduled_at')
    op.drop_column('community_posts', 'plan')
