"""promotions.title, reviews public at once, imported search history

Revision ID: b9d4e1f7a352
Revises: f6b2d9e4a317
Create Date: 2026-12-21 12:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b9d4e1f7a352"
down_revision: Union[str, Sequence[str], None] = "f6b2d9e4a317"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("promotions", sa.Column("title", sa.String(length=40), nullable=True))
    # Existing promotions get their category name as the title: "Пальто". The push text
    # puts "Скидка −30%" / "Акция" in front of it, so the title must not repeat that head.
    op.execute(
        """
        UPDATE promotions p
        SET title = left(c.name_ru, 40)
        FROM categories c
        WHERE c.id = p.category_id
        """
    )
    op.alter_column("promotions", "title", existing_type=sa.String(length=40), nullable=False)

    # Reviews are public at once now; those waiting for an admin go live.
    op.execute("UPDATE shop_reviews SET status = 'approved' WHERE status = 'pending'")

    # The default fills the existing rows; new ones get theirs from the model.
    op.add_column(
        "search_history",
        sa.Column("imported", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.alter_column("search_history", "imported", server_default=None)


def downgrade() -> None:
    # Reviews published by upgrade() stay approved: which of them were pending is not kept.
    op.drop_column("search_history", "imported")
    op.drop_column("promotions", "title")
