"""user_identities, shops.additional_info, category pins, guest devices, popular searches

Revision ID: f6b2d9e4a317
Revises: d8e2a5b7c416
Create Date: 2026-12-19 15:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f6b2d9e4a317"
down_revision: Union[str, Sequence[str], None] = "d8e2a5b7c416"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "user_identities",
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("provider", sa.String(length=16), nullable=False),
        sa.Column("subject", sa.String(length=255), nullable=False),
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider", "subject", name="uq_user_identities_provider_subject"),
        sa.UniqueConstraint("user_id", "provider", name="uq_user_identities_user_provider"),
    )
    op.add_column("shops", sa.Column("additional_info", sa.Text(), nullable=True))
    op.add_column("categories", sa.Column("color", sa.String(length=7), nullable=True))
    op.add_column("categories", sa.Column("marker_icon", sa.String(length=255), nullable=True))
    op.create_index("ix_search_history_searched_at", "search_history", ["searched_at"])
    op.alter_column("device_tokens", "user_id", existing_type=sa.BigInteger(), nullable=True)
    # The defaults fill the existing rows; new ones get theirs from the model.
    op.add_column(
        "device_tokens",
        sa.Column("language", sa.String(length=16), nullable=False, server_default="ru"),
    )
    op.add_column(
        "device_tokens",
        sa.Column("notify_promotions", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.alter_column("device_tokens", "language", server_default=None)
    op.alter_column("device_tokens", "notify_promotions", server_default=None)


def downgrade() -> None:
    op.execute("DELETE FROM device_tokens WHERE user_id IS NULL")
    op.drop_column("device_tokens", "notify_promotions")
    op.drop_column("device_tokens", "language")
    op.alter_column("device_tokens", "user_id", existing_type=sa.BigInteger(), nullable=False)
    op.drop_index("ix_search_history_searched_at", table_name="search_history")
    op.drop_column("categories", "marker_icon")
    op.drop_column("categories", "color")
    op.drop_column("shops", "additional_info")
    op.drop_table("user_identities")
