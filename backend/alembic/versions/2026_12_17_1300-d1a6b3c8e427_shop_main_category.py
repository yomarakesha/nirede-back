"""shops.main_category_id: the root category the owner chose

Existing shops keep NULL and show the root of their first category, as before.

Revision ID: d1a6b3c8e427
Revises: c9e2f4a7b315
Create Date: 2026-12-17 13:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "d1a6b3c8e427"
down_revision: Union[str, Sequence[str], None] = "c9e2f4a7b315"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("shops", sa.Column("main_category_id", sa.BigInteger(), nullable=True))
    op.create_index("ix_shops_main_category_id", "shops", ["main_category_id"])
    op.create_foreign_key(
        "shops_main_category_id_fkey",
        "shops",
        "categories",
        ["main_category_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("shops_main_category_id_fkey", "shops", type_="foreignkey")
    op.drop_index("ix_shops_main_category_id", table_name="shops")
    op.drop_column("shops", "main_category_id")
