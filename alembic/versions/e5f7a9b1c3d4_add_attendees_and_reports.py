"""add attendees and reports

Revision ID: e5f7a9b1c3d4
Revises: d4e6f8a0b2c3
Create Date: 2026-12-05 19:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e5f7a9b1c3d4'
down_revision: Union[str, Sequence[str], None] = 'd4e6f8a0b2c3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'community_posts',
        sa.Column('attendees_count', sa.Integer(), server_default='0', nullable=False),
    )

    op.create_table(
        'community_attendees',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('post_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['post_id'], ['community_posts.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('post_id', 'user_id', name='uq_community_attendee'),
    )
    op.create_index(op.f('ix_community_attendees_id'), 'community_attendees', ['id'], unique=False)
    op.create_index(op.f('ix_community_attendees_post_id'), 'community_attendees', ['post_id'], unique=False)
    op.create_index(op.f('ix_community_attendees_user_id'), 'community_attendees', ['user_id'], unique=False)

    op.create_table(
        'community_reports',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('post_id', sa.Integer(), nullable=False),
        sa.Column('reporter_id', sa.Integer(), nullable=False),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['post_id'], ['community_posts.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['reporter_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_community_reports_id'), 'community_reports', ['id'], unique=False)
    op.create_index(op.f('ix_community_reports_post_id'), 'community_reports', ['post_id'], unique=False)
    op.create_index(op.f('ix_community_reports_reporter_id'), 'community_reports', ['reporter_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_community_reports_reporter_id'), table_name='community_reports')
    op.drop_index(op.f('ix_community_reports_post_id'), table_name='community_reports')
    op.drop_index(op.f('ix_community_reports_id'), table_name='community_reports')
    op.drop_table('community_reports')

    op.drop_index(op.f('ix_community_attendees_user_id'), table_name='community_attendees')
    op.drop_index(op.f('ix_community_attendees_post_id'), table_name='community_attendees')
    op.drop_index(op.f('ix_community_attendees_id'), table_name='community_attendees')
    op.drop_table('community_attendees')

    op.drop_column('community_posts', 'attendees_count')
