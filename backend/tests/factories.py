import itertools

from app.modules.users.models import User
from app.security import create_access_token

_SLUGS = itertools.count()


async def make_user(session, phone: str = "+99365123456", role: str = "user", **kw) -> User:
    user = User(phone=phone, role=role, **kw)
    session.add(user)
    await session.flush()
    return user


def auth_headers(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id, user.role)}"}


async def make_admin(session, phone: str = "+99361000000") -> User:
    return await make_user(session, phone=phone, role="admin")


async def make_mall(session, name: str = "Беркарар", kind: str = "mall", **kw):
    from decimal import Decimal

    from app.modules.malls.models import Mall

    defaults = {
        "name_ru": name,
        "name_tk": name,
        "address_ru": "ул. Ататюрка, 80",
        "address_tk": "Atatürk köç., 80",
        "lat": Decimal("37.913700"),
        "lng": Decimal("58.379700"),
    }
    mall = Mall(kind=kind, **{**defaults, **kw})
    session.add(mall)
    await session.flush()
    return mall


async def make_category(session, name: str, parent=None, **kw):
    from app.modules.categories.models import Category

    slug = kw.pop("slug", None) or f"{name}-{next(_SLUGS)}"
    cat = Category(
        name_ru=name,
        name_tk=kw.pop("name_tk", name),
        slug=slug,
        parent_id=parent.id if parent else None,
        **kw,
    )
    session.add(cat)
    await session.flush()
    return cat


async def make_women_tree(session):
    """Женщинам › Верхняя одежда › Пальто"""
    root = await make_category(session, "Женщинам", name_tk="Aýallara")
    outer = await make_category(session, "Верхняя одежда", root, name_tk="Daşky eşik")
    coat = await make_category(session, "Пальто", outer, name_tk="Palto")
    return root, outer, coat


async def make_shop(
    session,
    name: str,
    *,
    mall=None,
    floor=None,
    row=None,
    sector=None,
    number=None,
    categories=(),
    premium: bool = False,
    **kw,
):
    from datetime import timedelta
    from decimal import Decimal

    from app.modules.shops.models import Shop, Subscription, shop_categories
    from app.timeutil import utcnow

    shop = Shop(name=name, **kw)
    session.add(shop)
    await session.flush()
    await add_location(session, shop, mall=mall, floor=floor, row=row, sector=sector, number=number)
    for cat in categories:
        await session.execute(shop_categories.insert().values(shop_id=shop.id, category_id=cat.id))
    if premium:
        now = utcnow()
        session.add(
            Subscription(
                shop_id=shop.id,
                starts_at=now - timedelta(days=1),
                ends_at=now + timedelta(days=29),
                amount=Decimal("30"),
            )
        )
    await session.flush()
    return shop


async def add_location(
    session,
    shop,
    *,
    mall=None,
    floor=None,
    row=None,
    sector=None,
    number=None,
    address="ул. Гёроглы, 1",
):
    """A place in `mall` (floor / row / sector by its kind) or a standalone address."""
    from decimal import Decimal

    from sqlalchemy import func, select

    from app.modules.shops.models import ShopLocation

    position = await session.scalar(select(func.count()).where(ShopLocation.shop_id == shop.id))
    if mall is not None:
        if floor is None and row is None and sector is None:
            if mall.kind == "mall":
                floor = 1
            elif mall.kind == "bazaar":
                row = "1"
            else:
                sector = "A"
        loc = ShopLocation(
            mall_id=mall.id, floor=floor, row=row, sector=sector, number=number or "1"
        )
    else:
        loc = ShopLocation(address=address, lat=Decimal("37.9"), lng=Decimal("58.4"))
    loc.shop_id = shop.id
    loc.position = position
    session.add(loc)
    await session.flush()
    return loc


async def make_promotion(
    session,
    shop,
    category=None,
    *,
    kind: str = "discount",
    percent: int | None = 30,
    status="approved",
    **kw,
):
    """A promotion for `category` (default: the shop's first category)."""
    from datetime import timedelta

    from sqlalchemy import select

    from app.modules.promotions.models import Promotion
    from app.modules.shops.models import shop_categories
    from app.timeutil import utcnow

    if category is None:
        category_id = await session.scalar(
            select(shop_categories.c.category_id)
            .where(shop_categories.c.shop_id == shop.id)
            .limit(1)
        )
        if category_id is None:
            category_id = (await make_category(session, f"cat-{shop.name}")).id
            await session.execute(
                shop_categories.insert().values(shop_id=shop.id, category_id=category_id)
            )
    else:
        category_id = category.id
    now = utcnow()
    promo = Promotion(
        shop_id=shop.id,
        category_id=category_id,
        kind=kind,
        discount_percent=percent if kind == "discount" else None,
        description=kw.pop("description", "Скидка на пальто"),
        starts_at=kw.pop("starts_at", now - timedelta(days=1)),
        ends_at=kw.pop("ends_at", now + timedelta(days=10)),
        status=status,
        **kw,
    )
    session.add(promo)
    await session.flush()
    return promo
