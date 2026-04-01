"""add pdf template and subject fields

Revision ID: 4d3b2f7a5c1e
Revises: e80a09d44c9c
Create Date: 2026-04-01 10:45:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '4d3b2f7a5c1e'
down_revision = 'e80a09d44c9c'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('no_dues', schema=None) as batch_op:
        batch_op.add_column(sa.Column('subject_code', sa.String(length=50), nullable=True))
        batch_op.add_column(sa.Column('subject_name', sa.String(length=200), nullable=True))
        batch_op.add_column(sa.Column('assignment_dues', sa.String(length=120), nullable=True))
        batch_op.add_column(sa.Column('lab_dues', sa.String(length=120), nullable=True))
        batch_op.add_column(sa.Column('quiz_dues', sa.String(length=120), nullable=True))

    op.create_table(
        'pdf_template_settings',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('institution_name', sa.String(length=200), nullable=False),
        sa.Column('department_name', sa.String(length=200), nullable=False),
        sa.Column('form_title', sa.String(length=200), nullable=False),
        sa.Column('session_line', sa.String(length=120), nullable=False),
        sa.Column('set_line', sa.String(length=120), nullable=False),
        sa.Column('course_line', sa.String(length=120), nullable=False),
        sa.Column('student_name_label', sa.String(length=80), nullable=False),
        sa.Column('enrollment_label', sa.String(length=80), nullable=False),
        sa.Column('dues_heading', sa.String(length=80), nullable=False),
        sa.Column('subject_header', sa.String(length=80), nullable=False),
        sa.Column('faculty_header', sa.String(length=80), nullable=False),
        sa.Column('assignment_header', sa.String(length=80), nullable=False),
        sa.Column('lab_header', sa.String(length=80), nullable=False),
        sa.Column('quiz_header', sa.String(length=80), nullable=False),
        sa.Column('footer_label', sa.String(length=120), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )


def downgrade():
    op.drop_table('pdf_template_settings')

    with op.batch_alter_table('no_dues', schema=None) as batch_op:
        batch_op.drop_column('quiz_dues')
        batch_op.drop_column('lab_dues')
        batch_op.drop_column('assignment_dues')
        batch_op.drop_column('subject_name')
        batch_op.drop_column('subject_code')
