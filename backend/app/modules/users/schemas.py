from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.common import PatchModel
from app.enums import Language, SocialProvider, UserRole
from app.phone import normalize_phone

Phone = Annotated[str, AfterValidator(normalize_phone)]


class OtpRequest(BaseModel):
    phone: Phone


class OtpVerify(BaseModel):
    phone: Phone
    code: str = Field(pattern=r"^\d{4,6}$")
    # From `POST /auth/social`: connects the Google / Apple account to this phone.
    link_token: str | None = None


class SocialIn(BaseModel):
    provider: SocialProvider
    id_token: str = Field(min_length=1, max_length=8192)
    # Apple gives the name to the app only, at the first sign-in.
    name: str | None = Field(default=None, max_length=100)


class RefreshIn(BaseModel):
    refresh_token: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    phone: str
    name: str | None
    role: UserRole
    language: Language
    notify_promotions: bool


class UserUpdate(PatchModel):
    model_config = ConfigDict(extra="forbid")
    non_nullable = frozenset({"language", "notify_promotions"})

    name: str | None = Field(default=None, max_length=100)
    language: Language | None = None
    notify_promotions: bool | None = None


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class AuthOut(TokenPair):
    user: UserOut


class SocialOut(BaseModel):
    """Either `auth` (signed in) or `link_token`: the phone has to be confirmed first."""

    auth: AuthOut | None = None
    link_token: str | None = None
