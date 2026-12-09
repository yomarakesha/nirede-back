from fastapi import APIRouter, status

from app.deps import CurrentUser, SessionDep
from app.modules.sellers import service
from app.modules.sellers.schemas import MyShopOut
from app.modules.shops import service as shops
from app.modules.shops.schemas import ShopAdminOut, ShopApplication

me_router = APIRouter(prefix="/me/shops", tags=["me"])


@me_router.post("", status_code=status.HTTP_201_CREATED)
async def add_shop(body: ShopApplication, user: CurrentUser, session: SessionDep) -> ShopAdminOut:
    """ "Добавить магазин": the shop is shown after an admin approves it."""
    shop = await shops.submit_application(session, user, body)
    return await shops.load_detail(session, shop, admin=True)


@me_router.get("")
async def my_shops(user: CurrentUser, session: SessionDep) -> list[MyShopOut]:
    return await service.my_shops(session, user)
