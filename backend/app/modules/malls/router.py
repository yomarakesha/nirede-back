from fastapi import APIRouter

from app.deps import OptionalUser, SessionDep
from app.modules.malls import service
from app.modules.malls.models import Mall
from app.modules.malls.schemas import MallDetail, MallListItem

router = APIRouter(prefix="/malls", tags=["malls"])


@router.get("")
async def list_malls(session: SessionDep) -> list[MallListItem]:
    """All places ("Места")."""
    stmt = service.public_malls().order_by(Mall.sort_order, Mall.id)
    return await service.to_list_items(session, list(await session.scalars(stmt)))


@router.get("/{mall_id}")
async def get_mall(mall_id: int, session: SessionDep, user: OptionalUser) -> MallDetail:
    from app.modules.users.favorites import is_my_mall  # users depends on malls

    detail = await service.to_detail(session, mall_id)
    return detail.model_copy(update={"is_saved": await is_my_mall(session, user, mall_id)})
