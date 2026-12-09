"""redesign 2.0: simplified schema

- malls: `kind` (mall | bazaar) replaces layout/floors_count; one photo; text hours; map pin.
  Dropped: city, description, phone, opening times, mall_floors, mall_photos.
- cities dropped: the app covers one city.
- shops: several phones, telegram, imo, one-language description; a shop added from the app is
  the seller's application (`status`). Dropped: tagline, how_to_find, opening times.
  seller_applications and change_requests dropped (pending applications become pending shops).
- shop_locations: one-language address and a map pin for standalone shops; no city.
- promotions: kind + discount_percent + category + description. Dropped: title, badge, image.
- notifications: only a link to the promotion; text is built when read.
- categories: subtitle dropped.

Downgrade restores the columns and tables, not the data they held.

Revision ID: 7c3f1a9e2b44
Revises: 5d2e8c1f9a07
Create Date: 2026-12-09 12:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "7c3f1a9e2b44"
down_revision: Union[str, Sequence[str], None] = "5d2e8c1f9a07"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _malls() -> None:
    op.add_column("malls", sa.Column("kind", sa.String(length=16), nullable=True))
    op.add_column("malls", sa.Column("subtitle_ru", sa.String(length=100), nullable=True))
    op.add_column("malls", sa.Column("subtitle_tk", sa.String(length=100), nullable=True))
    op.add_column("malls", sa.Column("hours_ru", sa.String(length=100), nullable=True))
    op.add_column("malls", sa.Column("hours_tk", sa.String(length=100), nullable=True))
    op.add_column("malls", sa.Column("photo", sa.String(length=255), nullable=True))
    op.add_column("malls", sa.Column("lat", sa.Numeric(9, 6), nullable=True))
    op.add_column("malls", sa.Column("lng", sa.Numeric(9, 6), nullable=True))
    op.execute(
        """
        UPDATE malls SET
          kind = CASE WHEN layout = 'rows' THEN 'bazaar' ELSE 'mall' END,
          hours_ru = CASE WHEN opens_at IS NOT NULL AND closes_at IS NOT NULL THEN
            'ежедневно ' || to_char(opens_at, 'FMHH24:MI') || '–' || to_char(closes_at, 'FMHH24:MI')
          END,
          hours_tk = CASE WHEN opens_at IS NOT NULL AND closes_at IS NOT NULL THEN
            'her gün ' || to_char(opens_at, 'FMHH24:MI') || '–' || to_char(closes_at, 'FMHH24:MI')
          END,
          photo = (SELECT path FROM mall_photos p WHERE p.mall_id = malls.id
                   ORDER BY position LIMIT 1)
        """
    )
    op.alter_column("malls", "kind", nullable=False)
    op.drop_table("mall_photos")
    op.drop_table("mall_floors")
    op.drop_index("ix_malls_city_id", table_name="malls")
    op.drop_constraint("malls_city_id_fkey", "malls", type_="foreignkey")
    for column in (
        "city_id",
        "description_ru",
        "description_tk",
        "phone",
        "opens_at",
        "closes_at",
        "layout",
        "floors_count",
    ):
        op.drop_column("malls", column)


def _shops() -> None:
    op.add_column(
        "shops",
        sa.Column(
            "phones",
            postgresql.ARRAY(sa.String(length=16)),
            nullable=False,
            server_default="{}",
        ),
    )
    op.add_column("shops", sa.Column("description", sa.Text(), nullable=True))
    op.add_column("shops", sa.Column("telegram", sa.String(length=64), nullable=True))
    op.add_column("shops", sa.Column("imo", sa.String(length=16), nullable=True))
    op.add_column(
        "shops",
        sa.Column("status", sa.String(length=16), nullable=False, server_default="approved"),
    )
    op.add_column("shops", sa.Column("admin_comment", sa.Text(), nullable=True))
    op.add_column("shops", sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True))
    op.execute(
        """
        UPDATE shops SET
          phones = CASE WHEN phone IS NULL OR phone = '' THEN '{}'
                        ELSE ARRAY[left(phone, 16)]::varchar(16)[] END,
          description = COALESCE(description_ru, description_tk)
        """
    )
    op.alter_column("shops", "phones", server_default=None)
    op.alter_column("shops", "status", server_default=None)
    op.create_index("ix_shops_status", "shops", ["status"])
    for column in (
        "tagline_ru",
        "tagline_tk",
        "description_ru",
        "description_tk",
        "phone",
        "opens_at",
        "closes_at",
        "how_to_find_ru",
        "how_to_find_tk",
    ):
        op.drop_column("shops", column)


def _locations() -> None:
    op.add_column("shop_locations", sa.Column("address", sa.String(length=255), nullable=True))
    op.add_column("shop_locations", sa.Column("lat", sa.Numeric(9, 6), nullable=True))
    op.add_column("shop_locations", sa.Column("lng", sa.Numeric(9, 6), nullable=True))
    op.execute("UPDATE shop_locations SET address = COALESCE(address_ru, address_tk)")
    op.drop_constraint("ck_shop_location", "shop_locations", type_="check")
    op.drop_index("ix_shop_locations_city_id", table_name="shop_locations")
    op.drop_constraint("shop_locations_city_id_fkey", "shop_locations", type_="foreignkey")
    for column in ("city_id", "address_ru", "address_tk"):
        op.drop_column("shop_locations", column)
    op.create_check_constraint(
        "ck_shop_location",
        "shop_locations",
        "(mall_id IS NOT NULL AND number IS NOT NULL"
        " AND address IS NULL AND lat IS NULL AND lng IS NULL)"
        " OR (mall_id IS NULL AND address IS NOT NULL"
        " AND floor IS NULL AND row IS NULL AND number IS NULL)",
    )


def _applications_to_shops() -> None:
    """Pending applications for a new shop become pending shops of the applicant."""
    op.execute(
        """
        WITH apps AS (
          SELECT a.*, row_number() OVER () AS rn FROM seller_applications a
          WHERE a.status = 'pending' AND a.shop_id IS NULL
            AND ((a.mall_id IS NOT NULL AND a.number IS NOT NULL) OR a.address IS NOT NULL)
        ), shops_new AS (
          INSERT INTO shops (name, phones, is_active, status, owner_id, created_at, updated_at)
          SELECT shop_name, ARRAY[contact_phone]::varchar(16)[], true, 'pending', user_id,
                 created_at, created_at
          FROM apps ORDER BY rn
          RETURNING id, owner_id, created_at
        ), paired AS (
          SELECT s.id AS new_shop_id, a.mall_id, a.floor, a.row, a.number, a.address
          FROM shops_new s
          JOIN apps a ON a.user_id = s.owner_id AND a.created_at = s.created_at
        )
        INSERT INTO shop_locations (shop_id, position, mall_id, floor, row, number, address)
        SELECT new_shop_id, 0, mall_id,
               CASE WHEN mall_id IS NOT NULL THEN floor END,
               CASE WHEN mall_id IS NOT NULL THEN row END,
               CASE WHEN mall_id IS NOT NULL THEN number END,
               CASE WHEN mall_id IS NULL THEN address END
        FROM paired
        """
    )
    op.drop_table("seller_applications")
    op.drop_table("change_requests")


def _promotions() -> None:
    op.add_column("promotions", sa.Column("category_id", sa.BigInteger(), nullable=True))
    op.add_column("promotions", sa.Column("kind", sa.String(length=16), nullable=True))
    op.add_column("promotions", sa.Column("discount_percent", sa.SmallInteger(), nullable=True))
    op.add_column("promotions", sa.Column("description", sa.Text(), nullable=True))
    # "−30%" / "-30%" badges become discounts; anything else is a promo.
    op.execute(
        r"""
        UPDATE promotions SET
          discount_percent = CASE
            WHEN badge ~ '^\s*[−-]?\s*\d{1,2}\s*%\s*$'
             AND substring(badge from '\d+')::int BETWEEN 1 AND 99
            THEN substring(badge from '\d+')::int END,
          description = COALESCE(NULLIF(description_ru, ''), title_ru),
          category_id = (SELECT min(category_id) FROM shop_categories sc
                         WHERE sc.shop_id = promotions.shop_id)
        """
    )
    op.execute(
        "UPDATE promotions SET kind = CASE WHEN discount_percent IS NULL"
        " THEN 'promo' ELSE 'discount' END"
    )
    # A promotion needs a category; a shop without categories cannot keep its promotions.
    op.execute("DELETE FROM promotions WHERE category_id IS NULL")
    op.alter_column("promotions", "category_id", nullable=False)
    op.alter_column("promotions", "kind", nullable=False)
    op.alter_column("promotions", "description", nullable=False)
    op.create_foreign_key(
        "promotions_category_id_fkey",
        "promotions",
        "categories",
        ["category_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index("ix_promotions_category_id", "promotions", ["category_id"])
    op.create_check_constraint(
        "ck_promotion_discount",
        "promotions",
        "(kind = 'discount' AND discount_percent BETWEEN 1 AND 99)"
        " OR (kind = 'promo' AND discount_percent IS NULL)",
    )
    for column in ("title_ru", "title_tk", "badge", "description_ru", "description_tk", "image"):
        op.drop_column("promotions", column)


def _notifications() -> None:
    op.execute("DELETE FROM notifications WHERE promotion_id IS NULL")
    op.drop_constraint("notifications_promotion_id_fkey", "notifications", type_="foreignkey")
    op.create_foreign_key(
        "notifications_promotion_id_fkey",
        "notifications",
        "promotions",
        ["promotion_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.alter_column("notifications", "promotion_id", nullable=False)
    op.create_index("ix_notifications_promotion_id", "notifications", ["promotion_id"])
    for column in ("title_ru", "title_tk", "body_ru", "body_tk", "image"):
        op.drop_column("notifications", column)


def upgrade() -> None:
    """Upgrade schema."""
    _malls()
    _shops()
    _locations()
    _applications_to_shops()
    _promotions()
    _notifications()
    op.drop_table("cities")
    op.drop_column("categories", "subtitle_ru")
    op.drop_column("categories", "subtitle_tk")


def downgrade() -> None:
    """Downgrade schema. Restores structure only; data removed by the upgrade is gone."""
    op.add_column("categories", sa.Column("subtitle_tk", sa.String(length=100), nullable=True))
    op.add_column("categories", sa.Column("subtitle_ru", sa.String(length=100), nullable=True))

    op.create_table(
        "cities",
        sa.Column("name_ru", sa.String(length=100), nullable=False),
        sa.Column("name_tk", sa.String(length=100), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    # Existing malls and locations go to one placeholder city.
    op.execute("INSERT INTO cities (name_ru, name_tk, is_active) VALUES ('Ашхабад', 'Aşgabat', true)")

    # notifications
    op.add_column("notifications", sa.Column("image", sa.String(length=255), nullable=True))
    for column in ("title_ru", "title_tk"):
        op.add_column(
            "notifications",
            sa.Column(column, sa.String(length=200), nullable=False, server_default=""),
        )
    for column in ("body_ru", "body_tk"):
        op.add_column(
            "notifications", sa.Column(column, sa.Text(), nullable=False, server_default="")
        )
    for column in ("title_ru", "title_tk", "body_ru", "body_tk"):
        op.alter_column("notifications", column, server_default=None)
    op.drop_index("ix_notifications_promotion_id", table_name="notifications")
    op.alter_column("notifications", "promotion_id", nullable=True)
    op.drop_constraint("notifications_promotion_id_fkey", "notifications", type_="foreignkey")
    op.create_foreign_key(
        "notifications_promotion_id_fkey",
        "notifications",
        "promotions",
        ["promotion_id"],
        ["id"],
        ondelete="SET NULL",
    )

    # promotions
    op.add_column("promotions", sa.Column("image", sa.String(length=255), nullable=True))
    op.add_column("promotions", sa.Column("description_tk", sa.Text(), nullable=True))
    op.add_column("promotions", sa.Column("description_ru", sa.Text(), nullable=True))
    op.add_column("promotions", sa.Column("badge", sa.String(length=16), nullable=True))
    op.add_column("promotions", sa.Column("title_tk", sa.String(length=200), nullable=True))
    op.add_column("promotions", sa.Column("title_ru", sa.String(length=200), nullable=True))
    op.execute(
        """
        UPDATE promotions SET
          badge = CASE WHEN kind = 'discount' THEN '−' || discount_percent || '%' ELSE 'Акция' END,
          title_ru = left(description, 200), title_tk = left(description, 200),
          description_ru = description, description_tk = description
        """
    )
    for column in ("badge", "title_ru", "title_tk"):
        op.alter_column("promotions", column, nullable=False)
    op.drop_constraint("ck_promotion_discount", "promotions", type_="check")
    op.drop_index("ix_promotions_category_id", table_name="promotions")
    op.drop_constraint("promotions_category_id_fkey", "promotions", type_="foreignkey")
    for column in ("category_id", "kind", "discount_percent", "description"):
        op.drop_column("promotions", column)

    op.create_table(
        "change_requests",
        sa.Column("entity_type", sa.String(length=16), nullable=False),
        sa.Column("entity_id", sa.BigInteger(), nullable=False),
        sa.Column("author_id", sa.BigInteger(), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("admin_comment", sa.Text(), nullable=True),
        sa.Column("reviewed_by", sa.BigInteger(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reviewed_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_change_requests_author_id", "change_requests", ["author_id"])
    op.create_index("ix_change_requests_entity_id", "change_requests", ["entity_id"])
    op.create_index("ix_change_requests_status", "change_requests", ["status"])
    op.create_index(
        "uq_change_requests_one_pending",
        "change_requests",
        ["entity_type", "entity_id", "author_id"],
        unique=True,
        postgresql_where=sa.text("status = 'pending'"),
    )
    op.create_table(
        "seller_applications",
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("shop_id", sa.BigInteger(), nullable=True),
        sa.Column("shop_name", sa.String(length=100), nullable=False),
        sa.Column("mall_id", sa.BigInteger(), nullable=True),
        sa.Column("floor", sa.Integer(), nullable=True),
        sa.Column("row", sa.String(length=16), nullable=True),
        sa.Column("number", sa.String(length=16), nullable=True),
        sa.Column("city_id", sa.BigInteger(), nullable=True),
        sa.Column("address", sa.String(length=255), nullable=True),
        sa.Column("contact_phone", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("admin_comment", sa.Text(), nullable=True),
        sa.Column("reviewed_by", sa.BigInteger(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["city_id"], ["cities.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["mall_id"], ["malls.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["reviewed_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["shop_id"], ["shops.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_seller_applications_status", "seller_applications", ["status"])
    op.create_index("ix_seller_applications_user_id", "seller_applications", ["user_id"])
    # Shops still under review (or rejected) go back to applications. Without the status
    # column they would come back as live shops.
    op.execute(
        """
        INSERT INTO seller_applications
          (user_id, shop_name, mall_id, floor, row, number, city_id, address, contact_phone,
           status, admin_comment, reviewed_at, created_at, updated_at)
        SELECT s.owner_id, s.name, l.mall_id, l.floor, l.row, l.number,
               CASE WHEN l.mall_id IS NULL THEN (SELECT min(id) FROM cities) END,
               l.address, COALESCE(s.phones[1], u.phone), s.status, s.admin_comment,
               s.reviewed_at, s.created_at, s.updated_at
        FROM shops s
        JOIN users u ON u.id = s.owner_id
        LEFT JOIN LATERAL (
          SELECT * FROM shop_locations sl WHERE sl.shop_id = s.id ORDER BY sl.position LIMIT 1
        ) l ON true
        WHERE s.status <> 'approved'
        """
    )
    op.execute("DELETE FROM shops WHERE status <> 'approved'")

    # shop_locations
    op.add_column("shop_locations", sa.Column("address_tk", sa.String(length=255), nullable=True))
    op.add_column("shop_locations", sa.Column("address_ru", sa.String(length=255), nullable=True))
    op.add_column("shop_locations", sa.Column("city_id", sa.BigInteger(), nullable=True))
    op.execute(
        "UPDATE shop_locations SET address_ru = address, address_tk = address,"
        " city_id = (SELECT min(id) FROM cities)"
    )
    op.alter_column("shop_locations", "city_id", nullable=False)
    op.create_foreign_key(
        "shop_locations_city_id_fkey",
        "shop_locations",
        "cities",
        ["city_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index("ix_shop_locations_city_id", "shop_locations", ["city_id"])
    op.drop_constraint("ck_shop_location", "shop_locations", type_="check")
    op.create_check_constraint(
        "ck_shop_location",
        "shop_locations",
        "(mall_id IS NOT NULL AND number IS NOT NULL"
        " AND address_ru IS NULL AND address_tk IS NULL)"
        " OR (mall_id IS NULL AND address_ru IS NOT NULL"
        " AND floor IS NULL AND row IS NULL AND number IS NULL)",
    )
    for column in ("address", "lat", "lng"):
        op.drop_column("shop_locations", column)

    # shops
    op.add_column("shops", sa.Column("how_to_find_tk", sa.Text(), nullable=True))
    op.add_column("shops", sa.Column("how_to_find_ru", sa.Text(), nullable=True))
    op.add_column("shops", sa.Column("closes_at", sa.Time(), nullable=True))
    op.add_column("shops", sa.Column("opens_at", sa.Time(), nullable=True))
    op.add_column("shops", sa.Column("phone", sa.String(length=32), nullable=True))
    op.add_column("shops", sa.Column("description_tk", sa.Text(), nullable=True))
    op.add_column("shops", sa.Column("description_ru", sa.Text(), nullable=True))
    op.add_column("shops", sa.Column("tagline_tk", sa.String(length=100), nullable=True))
    op.add_column("shops", sa.Column("tagline_ru", sa.String(length=100), nullable=True))
    op.execute(
        "UPDATE shops SET phone = phones[1], description_ru = description,"
        " description_tk = description"
    )
    op.drop_index("ix_shops_status", table_name="shops")
    for column in (
        "phones",
        "description",
        "telegram",
        "imo",
        "status",
        "admin_comment",
        "reviewed_at",
    ):
        op.drop_column("shops", column)

    # malls
    op.add_column("malls", sa.Column("floors_count", sa.Integer(), nullable=True))
    op.add_column("malls", sa.Column("layout", sa.String(length=16), nullable=True))
    op.add_column("malls", sa.Column("closes_at", sa.Time(), nullable=True))
    op.add_column("malls", sa.Column("opens_at", sa.Time(), nullable=True))
    op.add_column("malls", sa.Column("phone", sa.String(length=32), nullable=True))
    op.add_column("malls", sa.Column("description_tk", sa.Text(), nullable=True))
    op.add_column("malls", sa.Column("description_ru", sa.Text(), nullable=True))
    op.add_column("malls", sa.Column("city_id", sa.BigInteger(), nullable=True))
    op.execute(
        """
        UPDATE malls SET
          layout = CASE WHEN kind = 'bazaar' THEN 'rows' ELSE 'floors' END,
          floors_count = CASE WHEN kind = 'mall' THEN GREATEST(1, COALESCE(
            (SELECT max(floor) FROM shop_locations l WHERE l.mall_id = malls.id), 1)) END,
          city_id = (SELECT min(id) FROM cities)
        """
    )
    op.alter_column("malls", "layout", nullable=False)
    op.alter_column("malls", "city_id", nullable=False)
    op.create_foreign_key(
        "malls_city_id_fkey", "malls", "cities", ["city_id"], ["id"], ondelete="RESTRICT"
    )
    op.create_index("ix_malls_city_id", "malls", ["city_id"])
    op.create_table(
        "mall_floors",
        sa.Column("mall_id", sa.BigInteger(), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("label_ru", sa.String(length=100), nullable=True),
        sa.Column("label_tk", sa.String(length=100), nullable=True),
        sa.Column("summary_ru", sa.String(length=255), nullable=False),
        sa.Column("summary_tk", sa.String(length=255), nullable=False),
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["mall_id"], ["malls.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("mall_id", "number"),
    )
    op.create_index("ix_mall_floors_mall_id", "mall_floors", ["mall_id"])
    op.create_table(
        "mall_photos",
        sa.Column("mall_id", sa.BigInteger(), nullable=False),
        sa.Column("path", sa.String(length=255), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["mall_id"], ["malls.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_mall_photos_mall_id", "mall_photos", ["mall_id"])
    op.execute(
        "INSERT INTO mall_photos (mall_id, path, position)"
        " SELECT id, photo, 0 FROM malls WHERE photo IS NOT NULL"
    )
    for column in ("kind", "subtitle_ru", "subtitle_tk", "hours_ru", "hours_tk", "photo", "lat", "lng"):
        op.drop_column("malls", column)
