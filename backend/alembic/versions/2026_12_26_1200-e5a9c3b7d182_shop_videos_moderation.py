"""shop_videos: a seller's video waits for an admin's review

Revision ID: e5a9c3b7d182
Revises: c3e7a5d1f948
Create Date: 2026-12-26 12:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e5a9c3b7d182"
down_revision: Union[str, Sequence[str], None] = "c3e7a5d1f948"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Videos posted before moderation stay public; new rows get their status from the model.
    op.add_column(
        "shop_videos",
        sa.Column("status", sa.String(length=16), nullable=False, server_default="approved"),
    )
    op.alter_column("shop_videos", "status", server_default=None)
    op.add_column("shop_videos", sa.Column("admin_comment", sa.Text(), nullable=True))
    op.create_index("ix_shop_videos_status", "shop_videos", ["status"])


def downgrade() -> None:
    # Without a status every row is public, so unapproved videos would leak into the feed.
    op.execute("DELETE FROM shop_videos WHERE status <> 'approved'")
    op.drop_index("ix_shop_videos_status", table_name="shop_videos")
    op.drop_column("shop_videos", "admin_comment")
    op.drop_column("shop_videos", "status")
