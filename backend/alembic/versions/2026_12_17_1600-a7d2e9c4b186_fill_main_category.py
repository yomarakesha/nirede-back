"""fill shops.main_category_id with the category the app showed so far

It is the root of the shop's first active category, by the catalog order. Without it, reordering
the catalog would move existing shops to another main category.

Revision ID: a7d2e9c4b186
Revises: f3b8d6a1c294
Create Date: 2026-12-17 16:00:00.000000

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a7d2e9c4b186"
down_revision: Union[str, Sequence[str], None] = "f3b8d6a1c294"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        WITH RECURSIVE up AS (
          SELECT id AS category_id, id AS node_id, parent_id FROM categories
          UNION ALL
          SELECT up.category_id, p.id, p.parent_id
          FROM up JOIN categories p ON p.id = up.parent_id
        ), firsts AS (
          SELECT DISTINCT ON (sc.shop_id) sc.shop_id, root.id AS root_id
          FROM shop_categories sc
          JOIN categories c ON c.id = sc.category_id AND c.is_active
          JOIN up ON up.category_id = c.id AND up.parent_id IS NULL
          JOIN categories root ON root.id = up.node_id AND root.is_active
          ORDER BY sc.shop_id, c.sort_order, c.id
        )
        UPDATE shops s SET main_category_id = f.root_id
        FROM firsts f WHERE f.shop_id = s.id AND s.main_category_id IS NULL
        """
    )


def downgrade() -> None:
    """Nothing to undo: filled values cannot be told from chosen ones."""
