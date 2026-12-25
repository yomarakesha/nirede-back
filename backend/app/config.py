import re
from functools import lru_cache
from pathlib import Path

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.phone import normalize_phone

PLACEHOLDER_SECRET = "change-me-to-a-long-random-secret-of-32-plus-bytes"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    env: str = "dev"  # dev | prod
    sms_debug_log: bool = False
    database_url: str = "postgresql+asyncpg://nirede:nirede@localhost:5433/nirede"
    test_database_url: str = "postgresql+asyncpg://nirede:nirede@localhost:5433/nirede_test"
    jwt_secret: str = PLACEHOLDER_SECRET
    access_ttl_minutes: int = 30
    refresh_ttl_days: int = 30
    otp_ttl_minutes: int = 5
    otp_max_attempts: int = 5
    # Codes sent per client IP. Mobile operators put many people behind one address,
    # so these are far above the limits per phone.
    otp_per_ip_hour: int = 60
    otp_per_ip_day: int = 300
    # Sign-in with Google / Apple: client ids whose id_token is accepted (JSON list in env).
    # Google: the web (server) client id; Apple: the app's bundle id. Empty: switched off.
    google_client_ids: list[str] = []
    apple_client_ids: list[str] = []
    # Time to confirm the phone after the first sign-in with Google / Apple.
    social_link_ttl_minutes: int = 30
    # Pushes: the service account key (JSON) of the Firebase project. Unset: only logged.
    fcm_credentials_file: Path | None = None
    # "Часто ищут": a query is shown once this many different users have searched for it.
    popular_min_users: int = 3
    popular_days: int = 30
    media_dir: Path = Path("media")
    media_url: str = "/media"
    timezone: str = "Asia/Ashgabat"
    cors_origins: list[str] = []  # JSON in env, e.g. CORS_ORIGINS=["http://localhost:3000"]
    # Development only: this phone logs in with this fixed code, no SMS and no rate limit.
    test_login_phone: str | None = None
    test_login_code: str | None = None

    @model_validator(mode="after")
    def _strong_secret_in_prod(self) -> "Settings":
        if self.env == "prod" and (
            self.jwt_secret == PLACEHOLDER_SECRET or len(self.jwt_secret) < 32
        ):
            raise ValueError("JWT_SECRET must be set to a random value of 32+ bytes in prod")
        return self

    @field_validator("fcm_credentials_file", mode="before")
    @classmethod
    def _empty_is_unset(cls, value: object) -> object:
        return value or None  # Path("") would be the current directory

    @model_validator(mode="after")
    def _fcm_credentials_exist(self) -> "Settings":
        if self.fcm_credentials_file and not self.fcm_credentials_file.is_file():
            raise ValueError(f"FCM_CREDENTIALS_FILE not found: {self.fcm_credentials_file}")
        return self

    @model_validator(mode="after")
    def _test_login_pair(self) -> "Settings":
        if (self.test_login_phone is None) != (self.test_login_code is None):
            raise ValueError("TEST_LOGIN_PHONE and TEST_LOGIN_CODE must be set together")
        if self.test_login_code is not None and not re.fullmatch(r"\d{5}", self.test_login_code):
            # /auth/otp/verify takes exactly 5 digits; another code could never sign in.
            raise ValueError("TEST_LOGIN_CODE must be 5 digits")
        if self.test_login_phone is not None:
            self.test_login_phone = normalize_phone(self.test_login_phone)
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
