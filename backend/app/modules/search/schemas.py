from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.modules.categories.schemas import CategoryBrief
from app.modules.malls.schemas import MallListItem
from app.modules.shops.schemas import ShopBrief

HISTORY_LIMIT = 20
MIN_QUERY = 2


def normalize_query(q: str) -> str:
    return " ".join(q.lower().split())


def _history_query(q: str) -> str:
    q = normalize_query(q)
    if len(q) < MIN_QUERY:
        raise ValueError("query_too_short")
    return q


class CategorySuggestion(CategoryBrief):
    path_ru: list[str]
    path_tk: list[str]
    shop_count: int


class MallCount(BaseModel):
    mall_id: int
    name_ru: str
    name_tk: str
    shop_count: int


class SuggestOut(BaseModel):
    categories: list[CategorySuggestion]
    malls_for_top_category: list[MallCount]
    shops: list[ShopBrief]


class SearchGroup(BaseModel):
    mall: MallListItem | None
    shop_count: int
    shops: list[ShopBrief]


class SearchOut(BaseModel):
    category: CategoryBrief | None
    total_shops: int
    total_malls: int
    # Shop-in-mall entries: a shop in two malls counts twice ("Показать 9 мест").
    total_places: int
    groups: list[SearchGroup]
    similar_categories: list[CategoryBrief]


class SearchHistoryIn(BaseModel):
    """One query after a search, or the whole list kept on the phone right after sign-in."""

    model_config = ConfigDict(extra="forbid")

    # Newest first.
    queries: list[Annotated[str, Field(max_length=100), AfterValidator(_history_query)]] = Field(
        min_length=1, max_length=HISTORY_LIMIT
    )


class SearchHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    query: str
    searched_at: datetime
