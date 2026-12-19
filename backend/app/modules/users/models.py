from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Table,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, TimestampMixin, str_enum
from app.enums import Language, SocialProvider, UserRole


class User(TimestampMixin, Base):
    __tablename__ = "users"

    phone: Mapped[str] = mapped_column(String(16), unique=True)
    name: Mapped[str | None] = mapped_column(String(100))
    role: Mapped[UserRole] = mapped_column(str_enum(UserRole), default=UserRole.user)
    language: Mapped[Language] = mapped_column(str_enum(Language), default=Language.ru)
    # Pushes about new promotions of favorite shops and of shops in "my malls".
    notify_promotions: Mapped[bool] = mapped_column(Boolean, default=True)


class UserIdentity(TimestampMixin, Base):
    """A Google or Apple account that signs in as the user; one of each per user."""

    __tablename__ = "user_identities"
    __table_args__ = (
        UniqueConstraint("provider", "subject", name="uq_user_identities_provider_subject"),
        UniqueConstraint("user_id", "provider", name="uq_user_identities_user_provider"),
    )

    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    provider: Mapped[SocialProvider] = mapped_column(str_enum(SocialProvider))
    # `sub` of the id_token: the account's permanent id, unlike its email.
    subject: Mapped[str] = mapped_column(String(255))


class OtpCode(TimestampMixin, Base):
    __tablename__ = "otp_codes"

    phone: Mapped[str] = mapped_column(String(16), index=True)
    # Who asked for the code, see `app.deps.client_network`. Null: not known, not limited.
    ip: Mapped[str | None] = mapped_column(String(45), index=True)
    code_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(Integer, default=0)


class RefreshToken(TimestampMixin, Base):
    __tablename__ = "refresh_tokens"

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


def _user_link(name: str, target: str) -> Table:
    return Table(
        name,
        Base.metadata,
        Column("user_id", BigInteger, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        Column(
            f"{target}_id",
            BigInteger,
            ForeignKey(f"{target}s.id", ondelete="CASCADE"),
            primary_key=True,
            index=True,
        ),
        Column("created_at", DateTime(timezone=True), server_default=func.now()),
    )


favorite_shops = _user_link("favorite_shops", "shop")
user_malls = _user_link("user_malls", "mall")
