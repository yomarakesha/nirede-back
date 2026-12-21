from fastapi import APIRouter
from fastapi import status as http
from sqlalchemy import select

from app.crud import delete_or_409, paginate
from app.deps import AdminUser, SessionDep
from app.enums import ModerationStatus
from app.modules.sellers.service import create_subscription
from app.modules.shops import service
from app.modules.shops.models import Shop
from app.modules.shops.schemas import (
    ApproveIn,
    ReviewIn,
    ShopAdminOut,
    ShopBrief,
    ShopCreate,
    ShopUpdate,
)
from app.pagination import Page, PageDep

router = APIRouter(prefix="/admin/shops", tags=["admin: shops"])


@router.get("")
async def list_shops(
    _: AdminUser,
    session: SessionDep,
    page: PageDep,
    mall_id: int | None = None,
    status: ModerationStatus | None = None,
    q: str | None = None,
) -> Page[ShopBrief]:
    """`status=pending`: applications sent from the app ("Добавить магазин")."""
    stmt = select(Shop).order_by(Shop.name, Shop.id)
    if mall_id is not None:
        stmt = stmt.where(service.located(mall_id=mall_id, public=False))
    if status is not None:
        stmt = stmt.where(Shop.status == status)
    if q:
        stmt = stmt.where(Shop.name.ilike(f"%{q}%"))
    items, total = await paginate(session, stmt, page)
    return Page(items=await service.load_briefs(session, items, public=False), total=total)


@router.post("", status_code=http.HTTP_201_CREATED)
async def create_shop(body: ShopCreate, _: AdminUser, session: SessionDep) -> ShopAdminOut:
    shop = await service.create_shop(session, body)
    return await service.load_detail(session, shop, admin=True)


@router.get("/{shop_id}")
async def get_shop(shop_id: int, _: AdminUser, session: SessionDep) -> ShopAdminOut:
    shop = await service.get_shop_or_404(session, shop_id, public=False)
    return await service.load_detail(session, shop, admin=True)


@router.patch("/{shop_id}")
async def update_shop(
    shop_id: int, body: ShopUpdate, _: AdminUser, session: SessionDep
) -> ShopAdminOut:
    """An approved shop keeps at least one category: `409 shop_has_no_categories`."""
    shop = await service.get_shop_or_404(session, shop_id, public=False)
    await service.update_shop(session, shop, body)
    return await service.load_detail(session, shop, admin=True)


@router.delete("/{shop_id}", status_code=http.HTTP_204_NO_CONTENT)
async def delete_shop(shop_id: int, _: AdminUser, session: SessionDep) -> None:
    shop = await service.get_shop_or_404(session, shop_id, public=False)
    await delete_or_409(session, shop, "shop_in_use")


@router.post("/{shop_id}/approve")
async def approve_shop(
    shop_id: int, admin: AdminUser, session: SessionDep, body: ApproveIn | None = None
) -> ShopAdminOut:
    """Publish an application; its author becomes a seller.

    With `subscription`, the first subscription starts in the same transaction.
    """
    shop = await service.get_shop_or_404(session, shop_id, public=False)
    await service.approve_shop(session, shop, commit=False)
    if body is not None and body.subscription is not None:
        await create_subscription(session, shop, body.subscription, admin, commit=False)
    await session.commit()
    return await service.load_detail(session, shop, admin=True)


@router.post("/{shop_id}/reject")
async def reject_shop(
    shop_id: int, body: ReviewIn, _: AdminUser, session: SessionDep
) -> ShopAdminOut:
    shop = await service.get_shop_or_404(session, shop_id, public=False)
    await service.reject_shop(session, shop, body.comment)
    return await service.load_detail(session, shop, admin=True)
