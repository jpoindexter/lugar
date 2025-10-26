"""add_geo_provider_to_listings

Revision ID: 5267fff3a951
Revises: 001
Create Date: 2025-10-26 12:58:40.129516

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5267fff3a951'
down_revision: Union[str, None] = '001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add geo_provider column to listings table."""
    # Add geo_provider column (nullable, tracks which provider geocoded the listing)
    op.add_column(
        'listings',
        sa.Column('geo_provider', sa.String(length=20), nullable=True, comment='Geolocation provider used (radar, osm)')
    )

    # Create index for analytics queries
    op.create_index(
        'ix_listings_geo_provider',
        'listings',
        ['geo_provider'],
        unique=False
    )


def downgrade() -> None:
    """Remove geo_provider column from listings table."""
    # Drop index first
    op.drop_index('ix_listings_geo_provider', table_name='listings')

    # Drop column
    op.drop_column('listings', 'geo_provider')
