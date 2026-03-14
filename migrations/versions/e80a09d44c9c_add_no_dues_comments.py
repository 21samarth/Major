"""add no dues comments

Revision ID: e80a09d44c9c
Revises: 9676d85ba0d4
Create Date: 2026-03-12 00:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "e80a09d44c9c"
down_revision = "9676d85ba0d4"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "no_dues_comment",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nodues_id", sa.Integer(), nullable=False),
        sa.Column("author_user_id", sa.Integer(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["author_user_id"], ["user.id"]),
        sa.ForeignKeyConstraint(["nodues_id"], ["no_dues.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_no_dues_comment_author_user_id"), "no_dues_comment", ["author_user_id"], unique=False)
    op.create_index(op.f("ix_no_dues_comment_nodues_id"), "no_dues_comment", ["nodues_id"], unique=False)


def downgrade():
    op.drop_index(op.f("ix_no_dues_comment_nodues_id"), table_name="no_dues_comment")
    op.drop_index(op.f("ix_no_dues_comment_author_user_id"), table_name="no_dues_comment")
    op.drop_table("no_dues_comment")

