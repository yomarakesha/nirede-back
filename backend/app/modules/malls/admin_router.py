from fastapi import APIRouter, status
from sqlalchemy import select

from app.crud import delete_or_409, paginate
from app.deps import AdminUser, SessionDep
from app.modules.malls import service
from app.modules.malls.models import Mall, MallKind
from app.modules.malls.schemas import MallAdminOut, MallCreate, MallUpdate
from app.pagination import Page, PageDep

router = APIRouter(prefix="/admin/malls", tags=["admin: malls"])


async def _out(session, mall: Mall) -> MallAdminOut:
    counts = await service.shop_counts(session, [mall.id])
    return MallAdminOut.model_validate(mall).model_copy(
        update={"shop_count": counts.get(mall.id, 0)}
    )


@router.get("")
async def list_malls(
    _: AdminUser, session: SessionDep, page: PageDep, kind: MallKind | None = None
) -> Page[MallAdminOut]:
    stmt = select(Mall).order_by(Mall.sort_order, Mall.id)
    if kind is not None:
        stmt = stmt.where(Mall.kind == kind)
    items, total = await paginate(session, stmt, page)
    counts = await service.shop_counts(session, [m.id for m in items])
    return Page(
        items=[
            MallAdminOut.model_validate(m).model_copy(update={"shop_count": counts.get(m.id, 0)})
            for m in items
        ],
        total=total,
    )


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_mall(body: MallCreate, _: AdminUser, session: SessionDep) -> MallAdminOut:
    mall = Mall(**body.model_dump())
    session.add(mall)
    await session.commit()
    return await _out(session, mall)


@router.get("/{mall_id}")
async def get_mall(mall_id: int, _: AdminUser, session: SessionDep) -> MallAdminOut:
    return await _out(session, await service.get_mall_or_404(session, mall_id))


@router.patch("/{mall_id}")
async def update_mall(
    mall_id: int, body: MallUpdate, _: AdminUser, session: SessionDep
) -> MallAdminOut:
    mall = await service.get_mall_or_404(session, mall_id)
    await service.update_mall(session, mall, body)
    return await _out(session, mall)


@router.delete("/{mall_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_mall(mall_id: int, _: AdminUser, session: SessionDep) -> None:
    await delete_or_409(session, await service.get_mall_or_404(session, mall_id), "mall_in_use")
