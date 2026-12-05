"""add community rooms

Revision ID: f6a8b0c2d4e6
Revises: e5f7a9b1c3d4
Create Date: 2026-12-05 19:25:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f6a8b0c2d4e6'
down_revision: Union[str, Sequence[str], None] = 'e5f7a9b1c3d4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'community_rooms',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=80), nullable=False),
        sa.Column('description', sa.String(length=200), nullable=True),
        sa.Column('category', sa.String(length=30), server_default='general', nullable=False),
        sa.Column('created_by', sa.Integer(), nullable=False),
        sa.Column('posts_count', sa.Integer(), server_default='0', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_community_rooms_id'), 'community_rooms', ['id'], unique=False)
    op.create_index(op.f('ix_community_rooms_created_by'), 'community_rooms', ['created_by'], unique=False)

    op.add_column(
        'community_posts',
        sa.Column('room_id', sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        'fk_community_posts_room',
        'community_posts',
        'community_rooms',
        ['room_id'],
        ['id'],
        ondelete='SET NULL',
    )
    op.create_index(op.f('ix_community_posts_room_id'), 'community_posts', ['room_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_community_posts_room_id'), table_name='community_posts')
    op.drop_constraint('fk_community_posts_room', 'community_posts', type_='foreignkey')
    op.drop_column('community_posts', 'room_id')

    op.drop_index(op.f('ix_community_rooms_created_by'), table_name='community_rooms')
    op.drop_index(op.f('ix_community_rooms_id'), table_name='community_rooms')
    op.drop_table('community_rooms')
