from urllib.parse import parse_qsl, urlencode

from starlette.types import ASGIApp, Receive, Scope, Send

# What a client sends for "no value": `?mall_id=`, or JavaScript's String(null) / String(undefined).
_EMPTY = frozenset({"", "null", "undefined"})


class DropEmptyQueryParams:
    """Removes query parameters without a value, so they fall back to their defaults.

    FastAPI does not read `?mall_id=` as "no mall_id": it answers 422 `int_parsing`.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["query_string"]:
            pairs = parse_qsl(scope["query_string"].decode("latin-1"), keep_blank_values=True)
            kept = [(k, v) for k, v in pairs if v.strip() not in _EMPTY]
            if len(kept) != len(pairs):
                scope = {**scope, "query_string": urlencode(kept).encode("latin-1")}
        await self.app(scope, receive, send)
