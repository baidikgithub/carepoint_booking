"""Application settings, loaded from environment variables and the project-root .env file."""
from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

# carepoint_booking/ (one .env shared by docker compose, the backend and the frontend)
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "CarePoint Service Booking API"

    # Database: either a full DATABASE_URL, or the individual POSTGRES_* parts.
    database_url: str | None = None
    postgres_user: str | None = None
    postgres_password: str | None = None
    postgres_db: str | None = None
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    # Authentication
    jwt_secret: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=720, gt=0)

    # Comma-separated list of allowed browser origins
    cors_origins: str = "http://localhost:5173"

    # Comma-separated list of services offered by the clinic (shown in the admin dropdown)
    services: str = Field(min_length=1)

    # Initial admin account, created on startup if it does not exist yet
    admin_name: str = "Administrator"
    admin_email: str | None = None
    admin_password: str | None = None

    @model_validator(mode="after")
    def _require_database_settings(self):
        if not self.database_url and not (self.postgres_user and self.postgres_password and self.postgres_db):
            raise ValueError("Set DATABASE_URL, or POSTGRES_USER, POSTGRES_PASSWORD and POSTGRES_DB, in .env")
        return self

    @property
    def sqlalchemy_url(self) -> str:
        if self.database_url:
            return self.database_url
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        ).render_as_string(hide_password=False)

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def service_list(self) -> list[str]:
        seen: dict[str, str] = {}
        for name in self.services.split(","):
            name = " ".join(name.split())
            if name and name.lower() not in seen:
                seen[name.lower()] = name
        return list(seen.values())


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
