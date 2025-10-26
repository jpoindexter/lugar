"""Initial migration: listings, scraping_runs, notifications tables

Revision ID: 001
Revises:
Create Date: 2025-10-26 11:10:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create scraping_runs table
    op.create_table(
        'scraping_runs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('source', sa.String(length=50), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('started_at', sa.DateTime(), nullable=False),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('duration_seconds', sa.Float(), nullable=True),
        sa.Column('listings_found', sa.Integer(), nullable=True),
        sa.Column('new_listings', sa.Integer(), nullable=True),
        sa.Column('updated_listings', sa.Integer(), nullable=True),
        sa.Column('pages_scraped', sa.Integer(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('error_type', sa.String(length=100), nullable=True),
        sa.Column('traceback', sa.Text(), nullable=True),
        sa.Column('config', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_scraping_runs_source'), 'scraping_runs', ['source'], unique=False)
    op.create_index(op.f('ix_scraping_runs_status'), 'scraping_runs', ['status'], unique=False)
    op.create_index(op.f('ix_scraping_runs_started_at'), 'scraping_runs', ['started_at'], unique=False)

    # Create listings table
    op.create_table(
        'listings',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('external_id', sa.String(length=255), nullable=False),
        sa.Column('source', sa.String(length=50), nullable=False),
        sa.Column('title', sa.String(length=500), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('url', sa.Text(), nullable=False),
        sa.Column('address', sa.String(length=500), nullable=True),
        sa.Column('neighborhood', sa.String(length=200), nullable=True),
        sa.Column('district', sa.String(length=200), nullable=True),
        sa.Column('city', sa.String(length=100), nullable=False),
        sa.Column('postal_code', sa.String(length=20), nullable=True),
        sa.Column('latitude', sa.Float(), nullable=True),
        sa.Column('longitude', sa.Float(), nullable=True),
        sa.Column('price', sa.Integer(), nullable=False),
        sa.Column('deposit', sa.Integer(), nullable=True),
        sa.Column('agency_fee', sa.Integer(), nullable=True),
        sa.Column('size', sa.Integer(), nullable=True),
        sa.Column('bedrooms', sa.Integer(), nullable=True),
        sa.Column('bathrooms', sa.Float(), nullable=True),
        sa.Column('floor', sa.String(length=20), nullable=True),
        sa.Column('features', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('photos', sa.JSON(), nullable=True),
        sa.Column('photo_count', sa.Integer(), nullable=True),
        sa.Column('has_video', sa.Boolean(), nullable=True),
        sa.Column('has_virtual_tour', sa.Boolean(), nullable=True),
        sa.Column('ai_score', sa.Integer(), nullable=True),
        sa.Column('ai_reasoning', sa.Text(), nullable=True),
        sa.Column('ai_pros', sa.JSON(), nullable=True),
        sa.Column('ai_cons', sa.JSON(), nullable=True),
        sa.Column('ai_red_flags', sa.JSON(), nullable=True),
        sa.Column('ai_analyzed_at', sa.DateTime(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('is_favorited', sa.Boolean(), nullable=False),
        sa.Column('viewed_at', sa.DateTime(), nullable=True),
        sa.Column('contacted_at', sa.DateTime(), nullable=True),
        sa.Column('first_seen_at', sa.DateTime(), nullable=False),
        sa.Column('last_seen_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('scraping_run_id', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['scraping_run_id'], ['scraping_runs.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_listings_external_id'), 'listings', ['external_id'], unique=True)
    op.create_index(op.f('ix_listings_source'), 'listings', ['source'], unique=False)
    op.create_index(op.f('ix_listings_neighborhood'), 'listings', ['neighborhood'], unique=False)
    op.create_index(op.f('ix_listings_price'), 'listings', ['price'], unique=False)
    op.create_index(op.f('ix_listings_size'), 'listings', ['size'], unique=False)
    op.create_index(op.f('ix_listings_bedrooms'), 'listings', ['bedrooms'], unique=False)
    op.create_index(op.f('ix_listings_ai_score'), 'listings', ['ai_score'], unique=False)
    op.create_index(op.f('ix_listings_is_active'), 'listings', ['is_active'], unique=False)
    op.create_index(op.f('ix_listings_is_favorited'), 'listings', ['is_favorited'], unique=False)
    op.create_index(op.f('ix_listings_first_seen_at'), 'listings', ['first_seen_at'], unique=False)

    # Create notifications table
    op.create_table(
        'notifications',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('listing_id', sa.Integer(), nullable=False),
        sa.Column('notification_type', sa.String(length=50), nullable=False),
        sa.Column('telegram_message_id', sa.String(length=100), nullable=True),
        sa.Column('telegram_chat_id', sa.String(length=100), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('acknowledged_at', sa.DateTime(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('retry_count', sa.Integer(), nullable=False),
        sa.Column('sent_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['listing_id'], ['listings.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_notifications_listing_id'), 'notifications', ['listing_id'], unique=False)
    op.create_index(op.f('ix_notifications_notification_type'), 'notifications', ['notification_type'], unique=False)
    op.create_index(op.f('ix_notifications_status'), 'notifications', ['status'], unique=False)
    op.create_index(op.f('ix_notifications_sent_at'), 'notifications', ['sent_at'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_notifications_sent_at'), table_name='notifications')
    op.drop_index(op.f('ix_notifications_status'), table_name='notifications')
    op.drop_index(op.f('ix_notifications_notification_type'), table_name='notifications')
    op.drop_index(op.f('ix_notifications_listing_id'), table_name='notifications')
    op.drop_table('notifications')

    op.drop_index(op.f('ix_listings_first_seen_at'), table_name='listings')
    op.drop_index(op.f('ix_listings_is_favorited'), table_name='listings')
    op.drop_index(op.f('ix_listings_is_active'), table_name='listings')
    op.drop_index(op.f('ix_listings_ai_score'), table_name='listings')
    op.drop_index(op.f('ix_listings_bedrooms'), table_name='listings')
    op.drop_index(op.f('ix_listings_size'), table_name='listings')
    op.drop_index(op.f('ix_listings_price'), table_name='listings')
    op.drop_index(op.f('ix_listings_neighborhood'), table_name='listings')
    op.drop_index(op.f('ix_listings_source'), table_name='listings')
    op.drop_index(op.f('ix_listings_external_id'), table_name='listings')
    op.drop_table('listings')

    op.drop_index(op.f('ix_scraping_runs_started_at'), table_name='scraping_runs')
    op.drop_index(op.f('ix_scraping_runs_status'), table_name='scraping_runs')
    op.drop_index(op.f('ix_scraping_runs_source'), table_name='scraping_runs')
    op.drop_table('scraping_runs')
