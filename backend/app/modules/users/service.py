from datetime import datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import ColumnElement, delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.enums import ModerationStatus, SocialProvider, UserRole
from app.modules.shops.models import Shop
from app.modules.users.models import OtpCode, RefreshToken, User, UserIdentity
from app.modules.users.schemas import AuthOut, SocialOut, TokenPair, UserOut
from app.modules.users.sms import SmsSender
from app.modules.users.social import SocialAccount
from app.security import (
    create_access_token,
    create_social_link_token,
    decode_social_link_token,
    generate_otp,
    generate_refresh_token,
    hash_otp,
    hash_token,
)
from app.timeutil import utcnow

OTP_PER_MINUTE = 1
OTP_PER_HOUR = 5
OTP_PER_DAY = 10
NAME_MAX = 100


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, detail)


async def _otp_count_since(session: AsyncSession, whose: ColumnElement[bool], since) -> int:
    stmt = select(func.count()).where(whose, OtpCode.created_at > since)
    return await session.scalar(stmt) or 0


def _is_test_login(phone: str) -> bool:
    return phone == get_settings().test_login_phone


async def _get_or_create_user(session: AsyncSession, phone: str) -> User:
    user = await session.scalar(select(User).where(User.phone == phone))
    if user is None:
        user = User(phone=phone)
        session.add(user)
    await session.commit()
    return user


async def _ip_limit_reached(session: AsyncSession, ip: str, now: datetime) -> bool:
    # Requests from one address run one at a time, so a burst cannot slip past the count.
    await session.execute(select(func.pg_advisory_xact_lock(func.hashtext(ip))))
    settings = get_settings()
    by_ip = OtpCode.ip == ip
    return (
        await _otp_count_since(session, by_ip, now - timedelta(hours=1)) >= settings.otp_per_ip_hour
        or await _otp_count_since(session, by_ip, now - timedelta(days=1))
        >= settings.otp_per_ip_day
    )


async def request_otp(
    session: AsyncSession, phone: str, sms: SmsSender, ip: str | None = None
) -> None:
    if _is_test_login(phone):
        return
    now = utcnow()
    by_phone = OtpCode.phone == phone
    if (
        await _otp_count_since(session, by_phone, now - timedelta(minutes=1)) >= OTP_PER_MINUTE
        or await _otp_count_since(session, by_phone, now - timedelta(hours=1)) >= OTP_PER_HOUR
        or await _otp_count_since(session, by_phone, now - timedelta(days=1)) >= OTP_PER_DAY
        or (ip is not None and await _ip_limit_reached(session, ip, now))
    ):
        raise HTTPException(status.HTTP_409_CONFLICT, "otp_rate_limited")
    # Rows live for the longest rate-limit window, then go.
    await session.execute(delete(OtpCode).where(OtpCode.created_at <= now - timedelta(days=1)))
    code = generate_otp()
    session.add(
        OtpCode(
            phone=phone,
            ip=ip,
            code_hash=hash_otp(phone, code),
            created_at=now,
            expires_at=now + timedelta(minutes=get_settings().otp_ttl_minutes),
        )
    )
    await session.commit()
    await sms.send(phone, f"Nirede: {code}")


async def verify_otp(
    session: AsyncSession, phone: str, code: str, link_token: str | None = None
) -> User:
    """The phone's user, created at the first sign-in.

    `link_token` is checked first, so an expired one does not use up the code.
    """
    social = decode_social_link_token(link_token) if link_token is not None else None
    user = await _check_otp(session, phone, code)
    if social is not None:
        await _link_identity(session, user, social)
    return user


async def _link_identity(session: AsyncSession, user: User, social: dict) -> None:
    """Connect the account from a link token; it replaces the user's other one of its kind."""
    provider = SocialProvider(social["provider"])
    await session.execute(
        delete(UserIdentity).where(
            UserIdentity.user_id == user.id, UserIdentity.provider == provider
        )
    )
    stmt = insert(UserIdentity).values(
        user_id=user.id, provider=provider, subject=social["subject"]
    )
    await session.execute(
        stmt.on_conflict_do_update(
            index_elements=["provider", "subject"],
            # An upsert bypasses the ORM's onupdate.
            set_={"user_id": user.id, "updated_at": func.now()},
        )
    )
    user.name = user.name or social["name"]
    await session.commit()


async def social_sign_in(
    session: AsyncSession, provider: SocialProvider, account: SocialAccount, name: str | None
) -> SocialOut:
    user = await session.scalar(
        select(User)
        .join(UserIdentity, UserIdentity.user_id == User.id)
        .where(UserIdentity.provider == provider, UserIdentity.subject == account.subject)
    )
    if user is not None:
        return SocialOut(auth=await sign_in(session, user))
    name = (name or account.name or "").strip()[:NAME_MAX] or None
    return SocialOut(link_token=create_social_link_token(provider, account.subject, name))


async def _check_otp(session: AsyncSession, phone: str, code: str) -> User:
    if _is_test_login(phone):
        if code != get_settings().test_login_code:
            raise _unauthorized("otp_invalid")
        return await _get_or_create_user(session, phone)
    otp = await session.scalar(
        select(OtpCode).where(OtpCode.phone == phone).order_by(OtpCode.id.desc()).limit(1)
    )
    if otp is None:
        raise _unauthorized("otp_invalid")
    if otp.expires_at <= utcnow():
        raise _unauthorized("otp_expired")
    # Reserve an attempt atomically before comparing; a NULL result means the limit is used up.
    attempts = await session.scalar(
        update(OtpCode)
        .where(OtpCode.id == otp.id, OtpCode.attempts < get_settings().otp_max_attempts)
        .values(attempts=OtpCode.attempts + 1)
        .returning(OtpCode.attempts)
    )
    if attempts is None:
        await session.commit()
        raise _unauthorized("otp_expired")
    if otp.code_hash != hash_otp(phone, code):
        await session.commit()
        raise _unauthorized("otp_invalid")

    # Expire instead of delete: the rows still count towards the request rate limits.
    await session.execute(update(OtpCode).where(OtpCode.phone == phone).values(expires_at=utcnow()))
    return await _get_or_create_user(session, phone)


async def issue_tokens(session: AsyncSession, user: User) -> TokenPair:
    raw = generate_refresh_token()
    session.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(raw),
            expires_at=utcnow() + timedelta(days=get_settings().refresh_ttl_days),
        )
    )
    await session.commit()
    return TokenPair(access_token=create_access_token(user.id, user.role), refresh_token=raw)


async def sign_in(session: AsyncSession, user: User) -> AuthOut:
    tokens = await issue_tokens(session, user)
    return AuthOut(**tokens.model_dump(), user=UserOut.model_validate(user))


async def _revoke_live_refresh(session: AsyncSession, raw: str) -> int:
    """Atomically revoke a live refresh token and return its user id; 401 if not live."""
    now = utcnow()
    user_id = await session.scalar(
        update(RefreshToken)
        .where(
            RefreshToken.token_hash == hash_token(raw),
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > now,
        )
        .values(revoked_at=now)
        .returning(RefreshToken.user_id)
    )
    if user_id is None:
        raise _unauthorized("invalid_refresh_token")
    return user_id


async def rotate_refresh(session: AsyncSession, raw: str) -> TokenPair:
    user = await session.get(User, await _revoke_live_refresh(session, raw))
    if user is None:
        raise _unauthorized("invalid_refresh_token")
    return await issue_tokens(session, user)


async def revoke_refresh(session: AsyncSession, raw: str) -> None:
    await _revoke_live_refresh(session, raw)
    await session.commit()


async def update_me(session: AsyncSession, user: User, data) -> User:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    await session.commit()
    return user


async def delete_account(session: AsyncSession, user: User) -> None:
    """Delete the user with their sessions, favorites, reviews, notifications and history.

    Approved shops are hidden and left without an owner, so an admin can bring one back;
    applications that were never published are deleted. Other tables follow by foreign key.
    """
    if user.role == UserRole.admin:
        raise HTTPException(status.HTTP_409_CONFLICT, "admin_account")
    own = Shop.owner_id == user.id
    await session.execute(delete(Shop).where(own, Shop.status != ModerationStatus.approved))
    await session.execute(update(Shop).where(own).values(is_active=False))
    await session.execute(delete(OtpCode).where(OtpCode.phone == user.phone))
    await session.delete(user)
    await session.commit()
