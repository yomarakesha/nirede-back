"""promotions.title: category name instead of the full label

Revision ID: c3e7a5d1f948
Revises: b9d4e1f7a352
Create Date: 2026-12-21 18:00:00.000000

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c3e7a5d1f948"
down_revision: Union[str, Sequence[str], None] = "b9d4e1f7a352"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # The first version of b9d4e1f7a352 filled titles with the full label
    # "Скидка −30% · Пальто"; the push text adds "Скидка −30%" again in front of the title.
    # Titles still equal to that label become the category name alone.
    op.execute(
        """
        UPDATE promotions p
        SET title = left(c.name_ru, 40)
        FROM categories c
        WHERE c.id = p.category_id
          AND p.title = left(
            CASE WHEN p.kind = 'discount'
                THEN 'Скидка −' || p.discount_percent || '% · ' || c.name_ru
                ELSE 'Акция · ' || c.name_ru
            END,
            40
          )
        """
    )


def downgrade() -> None:
    # Data-only fix: the old label is not restored.
    pass
