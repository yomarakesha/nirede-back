"""one kind of place: bazaars and jygyldyks become malls

- shop_locations: a shop in a bazaar or jygyldyk gets floor 1 and number "<row or sector>-<place>",
  e.g. row B, place 8 becomes floor 1, "B-8". `row` and `sector` are dropped.
- malls.kind is dropped.

Downgrade makes every place a mall; the former rows and sectors stay inside `number`.

Revision ID: c9e2f4a7b315
Revises: a4b8d2e6f013
Create Date: 2026-12-17 12:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "c9e2f4a7b315"
down_revision: Union[str, Sequence[str], None] = "a4b8d2e6f013"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_OLD = (
    "(mall_id IS NOT NULL AND number IS NOT NULL"
    " AND address IS NULL AND lat IS NULL AND lng IS NULL)"
    " OR (mall_id IS NULL AND address IS NOT NULL"
    " AND floor IS NULL AND row IS NULL AND sector IS NULL AND number IS NULL)"
)
_NEW = (
    "(mall_id IS NOT NULL AND floor IS NOT NULL AND number IS NOT NULL"
    " AND address IS NULL AND lat IS NULL AND lng IS NULL)"
    " OR (mall_id IS NULL AND address IS NOT NULL"
    " AND floor IS NULL AND number IS NULL)"
)


def upgrade() -> None:
    op.drop_constraint("ck_shop_location", "shop_locations", type_="check")
    # A result longer than VARCHAR(16) fails the migration instead of being cut.
    op.execute(
        """
        UPDATE shop_locations l SET
          number = concat_ws('-', NULLIF(COALESCE(l.row, l.sector), ''), l.number)
        FROM malls m WHERE m.id = l.mall_id AND m.kind <> 'mall'
        """
    )
    op.execute("UPDATE shop_locations SET floor = 1 WHERE mall_id IS NOT NULL AND floor IS NULL")
    op.drop_column("shop_locations", "row")
    op.drop_column("shop_locations", "sector")
    op.create_check_constraint("ck_shop_location", "shop_locations", _NEW)
    op.drop_column("malls", "kind")


def downgrade() -> None:
    op.add_column(
        "malls", sa.Column("kind", sa.String(length=16), nullable=False, server_default="mall")
    )
    op.alter_column("malls", "kind", server_default=None)
    op.drop_constraint("ck_shop_location", "shop_locations", type_="check")
    op.add_column("shop_locations", sa.Column("row", sa.String(length=16), nullable=True))
    op.add_column("shop_locations", sa.Column("sector", sa.String(length=16), nullable=True))
    op.create_check_constraint("ck_shop_location", "shop_locations", _OLD)
