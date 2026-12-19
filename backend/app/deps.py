from ipaddress import IPv6Address, ip_address, ip_network
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.enums import UserRole
from app.modules.users.models import User
from app.security import decode_access_token

SessionDep = Annotated[AsyncSession, Depends(get_session)]

_bearer = HTTPBearer(auto_error=False)
BearerDep = Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]


def client_network(request: Request) -> str | None:
    """The caller's public address; for IPv6 its /64, which one client controls whole.

    None for a local or private address: that is a proxy that does not pass X-Forwarded-For,
    and a limit on it would lock everyone out.
    """
    try:
        ip = ip_address(request.client.host if request.client else "")
    except ValueError:
        return None
    if isinstance(ip, IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    if not ip.is_global:
        return None
    if isinstance(ip, IPv6Address):
        return str(ip_network((ip, 64), strict=False).network_address)
    return str(ip)


ClientNetwork = Annotated[str | None, Depends(client_network)]


async def get_optional_user(session: SessionDep, creds: BearerDep) -> User | None:
    if creds is None:
        return None
    user = await session.get(User, decode_access_token(creds.credentials))
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid_token")
    return user


async def get_current_user(user: Annotated[User | None, Depends(get_optional_user)]) -> User:
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not_authenticated")
    return user


OptionalUser = Annotated[User | None, Depends(get_optional_user)]
CurrentUser = Annotated[User, Depends(get_current_user)]


def require_role(*roles: UserRole):
    async def _dep(user: CurrentUser) -> User:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "forbidden")
        return user

    return _dep


AdminUser = Annotated[User, Depends(require_role(UserRole.admin))]
SellerUser = Annotated[User, Depends(require_role(UserRole.seller, UserRole.admin))]
