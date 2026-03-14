"""add no dues comments

Revision ID: e80a09d44c9c
Revises: 6b5f57f17c58
Create Date: 2026-03-14 12:00:30.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'e80a09d44c9c'
down_revision = '6b5f57f17c58'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'no_dues_comment',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('nodues_id', sa.Integer(), nullable=False),
        sa.Column('author_user_id', sa.Integer(), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['author_user_id'], ['user.id']),
        sa.ForeignKeyConstraint(['nodues_id'], ['no_dues.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    with op.batch_alter_table('no_dues_comment', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_no_dues_comment_author_user_id'), ['author_user_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_no_dues_comment_nodues_id'), ['nodues_id'], unique=False)


def downgrade():
    with op.batch_alter_table('no_dues_comment', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_no_dues_comment_nodues_id'))
        batch_op.drop_index(batch_op.f('ix_no_dues_comment_author_user_id'))

    op.drop_table('no_dues_comment')
