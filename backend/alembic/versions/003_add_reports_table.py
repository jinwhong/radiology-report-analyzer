"""add reports table and report_entities association

Revision ID: 003
Revises: 002
Create Date: 2025-01-29

"""
from alembic import op
import sqlalchemy as sa
from database.models import UUID

# revision identifiers, used by Alembic.
revision = '003'
down_revision = '002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create reports table
    op.create_table('reports',
        sa.Column('id', UUID(), nullable=False),
        sa.Column('filename', sa.String(length=255), nullable=False),
        sa.Column('patient_name', sa.String(length=255), nullable=True),
        sa.Column('exam_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('upload_timestamp', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('raw_data', sa.Text(), nullable=False),
        sa.Column('ner_results', sa.Text(), nullable=True),
        sa.Column('translation_results', sa.Text(), nullable=True),
        sa.Column('has_translation', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('has_analysis', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('has_entities', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create report_entities association table
    op.create_table('report_entities',
        sa.Column('report_id', UUID(), nullable=False),
        sa.Column('entity_id', UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['entity_id'], ['entities.id'], ),
        sa.ForeignKeyConstraint(['report_id'], ['reports.id'], ),
        sa.PrimaryKeyConstraint('report_id', 'entity_id')
    )
    
    # Create indexes for better performance
    op.create_index(op.f('ix_reports_filename'), 'reports', ['filename'], unique=False)
    op.create_index(op.f('ix_reports_patient_name'), 'reports', ['patient_name'], unique=False)
    op.create_index(op.f('ix_reports_exam_date'), 'reports', ['exam_date'], unique=False)
    op.create_index(op.f('ix_reports_upload_timestamp'), 'reports', ['upload_timestamp'], unique=False)
    op.create_index(op.f('ix_report_entities_report_id'), 'report_entities', ['report_id'], unique=False)
    op.create_index(op.f('ix_report_entities_entity_id'), 'report_entities', ['entity_id'], unique=False)


def downgrade() -> None:
    # Drop indexes
    op.drop_index(op.f('ix_report_entities_entity_id'), table_name='report_entities')
    op.drop_index(op.f('ix_report_entities_report_id'), table_name='report_entities')
    op.drop_index(op.f('ix_reports_upload_timestamp'), table_name='reports')
    op.drop_index(op.f('ix_reports_exam_date'), table_name='reports')
    op.drop_index(op.f('ix_reports_patient_name'), table_name='reports')
    op.drop_index(op.f('ix_reports_filename'), table_name='reports')
    
    # Drop tables
    op.drop_table('report_entities')
    op.drop_table('reports')