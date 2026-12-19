"""otp_codes: client network, to limit requests per IP

Revision ID: d8e2a5b7c416
Revises: c3f8a1d6e204
Create Date: 2026-12-19 12:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d8e2a5b7c416"
down_revision: Union[str, Sequence[str], None] = "c3f8a1d6e204"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("otp_codes", sa.Column("ip", sa.String(length=45), nullable=True))
    op.create_index("ix_otp_codes_ip", "otp_codes", ["ip"])


def downgrade() -> None:
    op.drop_index("ix_otp_codes_ip", table_name="otp_codes")
    op.drop_column("otp_codes", "ip")
