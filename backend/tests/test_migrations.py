import os
import subprocess
import sys

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import get_settings

DB = "nirede_migration_check"


def _alembic(url: str, *args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "DATABASE_URL": url}
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args], env=env, capture_output=True, text=True
    )


async def test_data_migrations():
    """c9e2f4a7b315: row/sector + place becomes floor 1 + "B-8". a7d2e9c4b186: main category."""
    base = get_settings().test_database_url
    admin = create_async_engine(base, isolation_level="AUTOCOMMIT")
    name = f"{DB}_malls"
    async with admin.connect() as conn:
        await conn.execute(text(f"DROP DATABASE IF EXISTS {name}"))
        await conn.execute(text(f"CREATE DATABASE {name}"))
    url = base.rsplit("/", 1)[0] + f"/{name}"
    db = create_async_engine(url)
    try:
        up = _alembic(url, "upgrade", "a4b8d2e6f013")
        assert up.returncode == 0, up.stderr
        async with db.begin() as conn:
            await conn.execute(
                text(
                    "INSERT INTO malls (kind, name_ru, name_tk, address_ru, address_tk,"
                    " is_active, sort_order) SELECT k, k, k, 'a', 'a', true, 0"
                    " FROM unnest(ARRAY['mall', 'bazaar', 'jygyldyk']) k"
                )
            )
            await conn.execute(
                text(
                    "INSERT INTO shops (name, phones, is_active, status)"
                    " VALUES ('X', '{}', true, 'approved')"
                )
            )
            # Roots: hidden (first in order), b, a. The shop sells under all three.
            await conn.execute(
                text(
                    "INSERT INTO categories (name_ru, name_tk, slug, sort_order, is_active)"
                    " VALUES ('a', 'a', 'a', 0, true), ('b', 'b', 'b', 0, true),"
                    " ('hidden', 'h', 'hidden', 0, false)"
                )
            )
            await conn.execute(
                text(
                    "INSERT INTO categories"
                    " (name_ru, name_tk, slug, sort_order, is_active, parent_id)"
                    " SELECT 'kid', 'kid', slug || '-kid',"
                    " CASE slug WHEN 'hidden' THEN 0 WHEN 'b' THEN 1 ELSE 2 END, true, id"
                    " FROM categories"
                )
            )
            await conn.execute(
                text(
                    "INSERT INTO shop_categories (shop_id, category_id)"
                    " SELECT s.id, c.id FROM shops s, categories c WHERE c.parent_id IS NOT NULL"
                )
            )
            await conn.execute(
                text(
                    "INSERT INTO shop_locations (shop_id, position, mall_id, floor, row, sector,"
                    " number) SELECT s.id, 0, m.id,"
                    " CASE m.kind WHEN 'mall' THEN 3 END,"
                    " CASE m.kind WHEN 'bazaar' THEN 'B' END,"
                    " CASE m.kind WHEN 'jygyldyk' THEN 'C' END, '8' FROM malls m, shops s"
                )
            )
        up = _alembic(url, "upgrade", "c9e2f4a7b315")
        assert up.returncode == 0, up.stderr
        async with db.connect() as conn:
            rows = await conn.execute(
                text(
                    "SELECT m.name_ru, l.floor, l.number FROM shop_locations l"
                    " JOIN malls m ON m.id = l.mall_id ORDER BY m.name_ru"
                )
            )
            assert [tuple(r) for r in rows] == [
                ("bazaar", 1, "B-8"),
                ("jygyldyk", 1, "C-8"),
                ("mall", 3, "8"),
            ]
        up = _alembic(url, "upgrade", "a7d2e9c4b186")
        assert up.returncode == 0, up.stderr
        async with db.connect() as conn:
            main = await conn.scalar(
                text("SELECT c.slug FROM shops s JOIN categories c ON c.id = s.main_category_id")
            )
            assert main == "b"
    finally:
        await db.dispose()
        async with admin.connect() as conn:
            await conn.execute(text(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)"))
        await admin.dispose()


async def test_migrations_match_models():
    base = get_settings().test_database_url
    admin = create_async_engine(base, isolation_level="AUTOCOMMIT")
    async with admin.connect() as conn:
        await conn.execute(text(f"DROP DATABASE IF EXISTS {DB}"))
        await conn.execute(text(f"CREATE DATABASE {DB}"))
    try:
        url = base.rsplit("/", 1)[0] + f"/{DB}"
        up = _alembic(url, "upgrade", "head")
        assert up.returncode == 0, up.stderr
        check = _alembic(url, "check")
        assert check.returncode == 0, check.stdout + check.stderr
        down = _alembic(url, "downgrade", "base")
        assert down.returncode == 0, down.stderr
    finally:
        async with admin.connect() as conn:
            await conn.execute(text(f"DROP DATABASE IF EXISTS {DB} WITH (FORCE)"))
        await admin.dispose()
