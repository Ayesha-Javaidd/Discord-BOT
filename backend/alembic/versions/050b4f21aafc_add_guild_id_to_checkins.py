"""add guild_id to checkins

Revision ID: 050b4f21aafc
Revises: 989e51ed23b3
Create Date: 2025-08-24 01:40:26.835684
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '050b4f21aafc'
down_revision = '989e51ed23b3'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Upgrade schema."""
    # Add guild_id column to checkins table
    op.add_column('checkins', sa.Column('guild_id', sa.Integer(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    # Remove guild_id column if rolling back
    op.drop_column('checkins', 'guild_id')
