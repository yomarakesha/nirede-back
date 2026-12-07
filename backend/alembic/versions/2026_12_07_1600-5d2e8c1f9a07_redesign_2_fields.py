"""redesign 2.0 fields

Shop: tagline, description, instagram, tiktok. Category: subtitle (home tiles).
User: one `notify_promotions` flag replaces `notify_favorite_shops` and `notify_my_malls`.

Revision ID: 5d2e8c1f9a07
Revises: 1267c1600b6c
Create Date: 2026-12-07 16:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "5d2e8c1f9a07"
down_revision: Union[str, Sequence[str], None] = "1267c1600b6c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("shops", sa.Column("tagline_ru", sa.String(length=100), nullable=True))
    op.add_column("shops", sa.Column("tagline_tk", sa.String(length=100), nullable=True))
    op.add_column("shops", sa.Column("description_ru", sa.Text(), nullable=True))
    op.add_column("shops", sa.Column("description_tk", sa.Text(), nullable=True))
    op.add_column("shops", sa.Column("instagram", sa.String(length=64), nullable=True))
    op.add_column("shops", sa.Column("tiktok", sa.String(length=64), nullable=True))
    op.add_column("categories", sa.Column("subtitle_ru", sa.String(length=100), nullable=True))
    op.add_column("categories", sa.Column("subtitle_tk", sa.String(length=100), nullable=True))

    op.add_column(
        "users",
        sa.Column("notify_promotions", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    # Users who turned off both old switches stay silent.
    op.execute("UPDATE users SET notify_promotions = notify_favorite_shops OR notify_my_malls")
    op.alter_column("users", "notify_promotions", server_default=None)
    op.drop_column("users", "notify_favorite_shops")
    op.drop_column("users", "notify_my_malls")


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column(
        "users",
        sa.Column("notify_my_malls", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.add_column(
        "users",
        sa.Column("notify_favorite_shops", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.execute(
        "UPDATE users SET notify_favorite_shops = notify_promotions,"
        " notify_my_malls = notify_promotions"
    )
    op.alter_column("users", "notify_my_malls", server_default=None)
    op.alter_column("users", "notify_favorite_shops", server_default=None)
    op.drop_column("users", "notify_promotions")

    op.drop_column("categories", "subtitle_tk")
    op.drop_column("categories", "subtitle_ru")
    op.drop_column("shops", "tiktok")
    op.drop_column("shops", "instagram")
    op.drop_column("shops", "description_tk")
    op.drop_column("shops", "description_ru")
    op.drop_column("shops", "tagline_tk")
    op.drop_column("shops", "tagline_ru")
