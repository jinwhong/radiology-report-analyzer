"""simplify translations to one per entity

Revision ID: 002
Revises: 001
Create Date: 2025-01-27

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Drop the existing translations table to recreate with new schema
    op.drop_table('translations')
    
    # Create new translations table with simplified schema
    op.create_table('translations',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('entity_id', sa.UUID(), nullable=False),
        sa.Column('translation', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['entity_id'], ['entities.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('entity_id', name='_translation_entity_uc')
    )
    
    # Create index on entity_id for faster lookups
    op.create_index(op.f('ix_translations_entity_id'), 'translations', ['entity_id'], unique=True)


def downgrade() -> None:
    # Drop the simplified translations table
    op.drop_index(op.f('ix_translations_entity_id'), table_name='translations')
    op.drop_table('translations')
    
    # Recreate the original translations table with multiple translations per entity
    op.create_table('translations',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('entity_id', sa.UUID(), nullable=False),
        sa.Column('translation', sa.Text(), nullable=False),
        sa.Column('context_notes', sa.Text(), nullable=True),
        sa.Column('usage_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['entity_id'], ['entities.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create index on entity_id (non-unique in original schema)
    op.create_index(op.f('ix_translations_entity_id'), 'translations', ['entity_id'], unique=False)