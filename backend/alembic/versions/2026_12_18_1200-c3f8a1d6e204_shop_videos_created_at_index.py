"""shop_videos: index for the feed, newest first

Revision ID: c3f8a1d6e204
Revises: b5e1c7d3f902
Create Date: 2026-12-18 12:00:00.000000

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c3f8a1d6e204"
down_revision: Union[str, Sequence[str], None] = "b5e1c7d3f902"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index("ix_shop_videos_created_at_id", "shop_videos", ["created_at", "id"])


def downgrade() -> None:
    op.drop_index("ix_shop_videos_created_at_id", table_name="shop_videos")
