import logging
from collections import defaultdict

from fastapi import BackgroundTasks, HTTPException, status
from sqlalchemy import Select, delete, func, select, union, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import set_committed_value

from app import promo_text
from app.crud import rows_by_id
from app.enums import Language, ModerationStatus
from app.modules.malls.models import Mall
from app.modules.notifications.models import DeviceToken, Notification
from app.modules.notifications.push import PushMessage, PushSender
from app.modules.notifications.schemas import GuestDeviceIn, NotificationOut
from app.modules.promotions.models import Promotion, active_clause
from app.modules.promotions.service import is_active
from app.modules.shops.models import Shop, ShopLocation
from app.modules.shops.service import public_shops
from app.modules.users.models import User, favorite_shops, user_malls
from app.timeutil import utcnow

logger = logging.getLogger(__name__)


async def _shop_malls(session: AsyncSession, shop_ids: list[int]) -> dict[int, list[Mall]]:
    """Active malls each shop has a location in."""
    rows = await session.execute(
        select(ShopLocation.shop_id, Mall)
        .join(Mall, Mall.id == ShopLocation.mall_id)
        .where(ShopLocation.shop_id.in_(shop_ids), Mall.is_active)
        .distinct()
        .order_by(ShopLocation.shop_id, Mall.id)
    )
    result: dict[int, list[Mall]] = defaultdict(list)
    for shop_id, mall in rows:
        result[shop_id].append(mall)
    return result


def _name(row: Mall, lang: Language) -> str:
    return row.name_ru if lang == Language.ru else row.name_tk


def _place(malls: list[Mall], lang: Language) -> str | None:
    """The mall name tells where the shop is; a shop in several places gets none."""
    return _name(malls[0], lang) if len(malls) == 1 else None


async def to_out(session: AsyncSession, notifications: list[Notification]) -> list[NotificationOut]:
    promos = await rows_by_id(session, Promotion, {n.promotion_id for n in notifications})
    shops = await rows_by_id(session, Shop, {p.shop_id for p in promos.values()})
    malls = await _shop_malls(session, list(shops))
    out = []
    for n in notifications:
        promo = promos[n.promotion_id]
        shop = shops[promo.shop_id]
        out.append(
            NotificationOut(
                id=n.id,
                promotion_id=promo.id,
                shop_id=shop.id,
                text_ru=promo_text.push_body(shop.name, promo, Language.ru),
                text_tk=promo_text.push_body(shop.name, promo, Language.tk),
                place_ru=_place(malls[shop.id], Language.ru),
                place_tk=_place(malls[shop.id], Language.tk),
                image=shop.logo,
                read_at=n.read_at,
                created_at=n.created_at,
            )
        )
    return out


async def _recipient_ids(session: AsyncSession, shop: Shop, malls: list[Mall]) -> list[int]:
    by_favorite = (
        select(favorite_shops.c.user_id)
        .join(User, User.id == favorite_shops.c.user_id)
        .where(favorite_shops.c.shop_id == shop.id, User.notify_promotions)
    )
    queries = [by_favorite]
    if malls:
        queries.append(
            select(user_malls.c.user_id)
            .join(User, User.id == user_malls.c.user_id)
            .where(user_malls.c.mall_id.in_([m.id for m in malls]), User.notify_promotions)
        )
    return list(await session.scalars(union(*queries)))


async def _claim_announcement(session: AsyncSession, promotion: Promotion) -> bool:
    """Set `announced_at` unless someone already did. True when this call set it.

    The conditional UPDATE takes the row lock, so of two concurrent callers (approve and
    announce-due, or overlapping announce-due runs) only one wins; the other sees 0 rows
    once the winner commits.
    """
    announced_at = await session.scalar(
        update(Promotion)
        .where(Promotion.id == promotion.id, Promotion.announced_at.is_(None))
        .values(announced_at=utcnow())
        .returning(Promotion.announced_at)
        .execution_options(synchronize_session=False)
    )
    if announced_at is None:
        return False
    set_committed_value(promotion, "announced_at", announced_at)
    return True


async def notify_promotion_published(
    session: AsyncSession, promotion: Promotion
) -> list[Notification] | None:
    """Write feed entries for a promotion that is public now, once.

    Returns None when this call did not announce it: not active yet, shop hidden, or already
    announced. Promotions that start later are picked up by `announce_due`.
    """
    if not is_active(promotion) or promotion.announced_at is not None:
        return None
    shop = await session.scalar(public_shops().where(Shop.id == promotion.shop_id))
    if shop is None:
        return None
    if not await _claim_announcement(session, promotion):
        return None
    malls = (await _shop_malls(session, [shop.id]))[shop.id]
    notifications = [
        Notification(user_id=user_id, promotion_id=promotion.id)
        for user_id in await _recipient_ids(session, shop, malls)
    ]
    session.add_all(notifications)
    await session.commit()
    return notifications


async def push_messages(
    session: AsyncSession, promo: Promotion, notifications: list[Notification]
) -> list[PushMessage]:
    """One message per language with the device tokens of the recipients and of the guests."""
    of_users = (
        select(DeviceToken.token, User.language)
        .join(User, User.id == DeviceToken.user_id)
        .where(DeviceToken.user_id.in_([n.user_id for n in notifications]))
    )
    of_guests = select(DeviceToken.token, DeviceToken.language).where(
        DeviceToken.user_id.is_(None), DeviceToken.notify_promotions
    )
    by_language: dict[Language, list[str]] = defaultdict(list)
    for stmt in (of_users, of_guests):
        for token, language in await session.execute(stmt):
            by_language[language].append(token)
    if not by_language:
        return []
    shop = await session.get(Shop, promo.shop_id)
    malls = (await _shop_malls(session, [shop.id]))[shop.id]
    return [
        PushMessage(
            tokens,
            _place(malls, lang) or shop.name,
            promo_text.push_body(shop.name, promo, lang),
            {"promotion_id": promo.id},
        )
        for lang, tokens in by_language.items()
    ]


async def send_all(session: AsyncSession, messages: list[PushMessage], push: PushSender) -> None:
    """Deliver the messages and forget the devices that no longer exist."""
    # Sending may take minutes: give the connection back to the pool first.
    await session.commit()
    for m in messages:
        try:
            dead = await push.send(m.tokens, m.title, m.body, m.data)
        except Exception:
            logger.exception("push delivery failed")
            continue
        if dead:
            await session.execute(delete(DeviceToken).where(DeviceToken.token.in_(dead)))
            await session.commit()


async def announce_promotion(
    session: AsyncSession, promotion: Promotion, background: BackgroundTasks, push: PushSender
) -> None:
    notifications = await notify_promotion_published(session, promotion)
    if notifications is None:
        return
    messages = await push_messages(session, promotion, notifications)
    if messages:
        background.add_task(send_all, session, messages, push)


async def announce_due(session: AsyncSession, push: PushSender) -> int:
    """Announce approved promotions that have started but were not announced yet.

    Run periodically (`python -m app.cli announce-due`). A promotion of a hidden shop stays
    unannounced and is retried on the next run, so followers still hear about it if the shop
    becomes visible again before the promotion ends. Returns how many were announced.
    """
    due = list(
        await session.scalars(
            select(Promotion).where(active_clause(utcnow()), Promotion.announced_at.is_(None))
        )
    )
    announced = 0
    for promo in due:
        notifications = await notify_promotion_published(session, promo)
        if notifications is None:
            continue
        announced += 1
        await send_all(session, await push_messages(session, promo, notifications), push)
    return announced


async def mark_read(session: AsyncSession, user: User, notification_id: int) -> None:
    result = await session.execute(
        update(Notification)
        .where(Notification.id == notification_id, Notification.user_id == user.id)
        .values(read_at=func.coalesce(Notification.read_at, utcnow()))
    )
    if result.rowcount == 0:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "notification_not_found")
    await session.commit()


async def mark_all_read(session: AsyncSession, user: User) -> None:
    await session.execute(
        update(Notification)
        .where(Notification.user_id == user.id, Notification.read_at.is_(None))
        .values(read_at=utcnow())
    )
    await session.commit()


def _shown(stmt: Select, user: User) -> Select:
    """The user's feed. An entry hides while its promotion waits for review or was rejected:
    the text is built from the promotion, and an owner's edit is not public before approval."""
    return stmt.join(Promotion, Promotion.id == Notification.promotion_id).where(
        Notification.user_id == user.id, Promotion.status == ModerationStatus.approved
    )


def feed_query(user: User) -> Select:
    return _shown(select(Notification), user).order_by(
        Notification.created_at.desc(), Notification.id.desc()
    )


async def unread_count(session: AsyncSession, user: User) -> int:
    stmt = _shown(select(func.count()).select_from(Notification), user)
    return await session.scalar(stmt.where(Notification.read_at.is_(None))) or 0


async def register_device(session: AsyncSession, user: User, token: str, platform: str) -> None:
    stmt = insert(DeviceToken).values(user_id=user.id, token=token, platform=platform)
    stmt = stmt.on_conflict_do_update(
        index_elements=[DeviceToken.token],
        set_={"user_id": user.id, "platform": platform, "updated_at": func.now()},
    )
    await session.execute(stmt)
    await session.commit()


async def register_guest_device(session: AsyncSession, data: GuestDeviceIn) -> None:
    """The phone has no signed-in user now, so a token left by one is taken from them."""
    stmt = insert(DeviceToken).values(user_id=None, **data.model_dump())
    stmt = stmt.on_conflict_do_update(
        index_elements=[DeviceToken.token],
        set_={"user_id": None, **data.model_dump(exclude={"token"}), "updated_at": func.now()},
    )
    await session.execute(stmt)
    await session.commit()


async def remove_device(session: AsyncSession, user: User | None, token: str) -> None:
    """Forget the phone of the user, or of a guest without `user`."""
    owner = DeviceToken.user_id == user.id if user else DeviceToken.user_id.is_(None)
    await session.execute(delete(DeviceToken).where(DeviceToken.token == token, owner))
    await session.commit()
