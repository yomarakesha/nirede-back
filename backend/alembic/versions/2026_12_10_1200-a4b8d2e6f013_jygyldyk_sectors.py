"""jygyldyk (толкучка): a third kind of place; shops there are addressed by sector + place

- malls.kind gains the value `jygyldyk` (VARCHAR column, no schema change).
- shop_locations.sector: set only for a place in a jygyldyk.

Downgrade fails if any jygyldyk exists: move or delete those places first.

Revision ID: a4b8d2e6f013
Revises: 7c3f1a9e2b44
Create Date: 2026-12-10 12:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "a4b8d2e6f013"
down_revision: Union[str, Sequence[str], None] = "7c3f1a9e2b44"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_OLD = (
    "(mall_id IS NOT NULL AND number IS NOT NULL"
    " AND address IS NULL AND lat IS NULL AND lng IS NULL)"
    " OR (mall_id IS NULL AND address IS NOT NULL"
    " AND floor IS NULL AND row IS NULL AND number IS NULL)"
)
_NEW = (
    "(mall_id IS NOT NULL AND number IS NOT NULL"
    " AND address IS NULL AND lat IS NULL AND lng IS NULL)"
    " OR (mall_id IS NULL AND address IS NOT NULL"
    " AND floor IS NULL AND row IS NULL AND sector IS NULL AND number IS NULL)"
)


def upgrade() -> None:
    op.add_column("shop_locations", sa.Column("sector", sa.String(length=16), nullable=True))
    op.drop_constraint("ck_shop_location", "shop_locations", type_="check")
    op.create_check_constraint("ck_shop_location", "shop_locations", _NEW)


def downgrade() -> None:
    op.execute(
        "DO $$ BEGIN IF EXISTS (SELECT 1 FROM malls WHERE kind = 'jygyldyk') THEN"
        " RAISE EXCEPTION 'jygyldyk places exist; remove them before downgrade'; END IF; END $$"
    )
    op.drop_constraint("ck_shop_location", "shop_locations", type_="check")
    op.drop_column("shop_locations", "sector")
    op.create_check_constraint("ck_shop_location", "shop_locations", _OLD)
