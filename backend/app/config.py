# backend/app/config.py
from functools import lru_cache

from pydantic import PostgresDsn, RedisDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    env: str = "development"
    database_url: PostgresDsn = "postgresql+asyncpg://teamhub:teamhub@localhost:5432/teamhub"  # type: ignore[assignment]
    redis_url: RedisDsn = "redis://localhost:6379/0"  # type: ignore[assignment]

    jwt_secret: str = "dev-jwt-secret-change-in-production-32chars!!"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7

    cookie_name: str = "huddle_session"
    cookie_secure: bool = False
    cookie_domain: str | None = None

    frontend_url: str = "http://localhost:3000"

    google_client_id: str = "test-google-id"
    google_client_secret: str = "test-google-secret"
    github_client_id: str = "test-github-id"
    github_client_secret: str = "test-github-secret"
    oauth_redirect_base_url: str = "http://localhost:8000"

    resend_api_key: str = "test-resend-key"
    resend_from_email: str = "Huddle <noreply@huddle.dev>"

    magic_link_expire_minutes: int = 30

    r2_endpoint_url: str = "https://test.r2.cloudflarestorage.com"
    r2_access_key_id: str = "test-access-key"
    r2_secret_access_key: str = "test-secret-key"
    r2_bucket_name: str = "teamhub-dev"
    r2_presign_expires: int = 3600

    max_file_size_bytes: int = 25 * 1024 * 1024
    allowed_mime_types: str = "image/png,image/jpeg,image/gif,image/webp,application/pdf,text/plain,text/markdown,application/zip,video/mp4"

    sentry_dsn: str = ""

    github_app_id: str = "test-github-app-id"
    github_private_key: str = "test-github-private-key"
    github_webhook_secret: str = "test-github-webhook-secret"

    @property
    def is_production(self) -> bool:
        return self.env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]