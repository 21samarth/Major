"""add github link and description

Revision ID: 6b5f57f17c58
Revises: e80a09d44c9c
Create Date: 2026-03-12 00:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "6b5f57f17c58"
down_revision = "e80a09d44c9c"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("no_dues", schema=None) as batch_op:
        batch_op.add_column(sa.Column("github_link", sa.String(length=500), nullable=True))
        batch_op.add_column(sa.Column("final_description", sa.Text(), nullable=True))


def downgrade():
    with op.batch_alter_table("no_dues", schema=None) as batch_op:
        batch_op.drop_column("final_description")
        batch_op.drop_column("github_link")

