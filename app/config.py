import os
from enum import Enum
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel

# Load .env from the repo root or app/ regardless of the process cwd.
load_dotenv(Path(__file__).resolve().parent.parent / ".env")
load_dotenv(Path(__file__).resolve().parent / ".env")

_DEV_CORS_ORIGINS: tuple[str, ...] = (
    "http://localhost:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:3001",
)


def _parse_cors_origins(*, include_dev_defaults: bool) -> list[str]:
    raw = os.environ.get("CORS_ALLOWED_ORIGINS", "")
    origins: list[str] = []
    seen: set[str] = set()
    for item in raw.split(","):
        origin = item.strip().rstrip("/")
        if not origin or origin in seen or origin == "*":
            continue
        seen.add(origin)
        origins.append(origin)
    if include_dev_defaults:
        for origin in _DEV_CORS_ORIGINS:
            if origin not in seen:
                seen.add(origin)
                origins.append(origin)
    return origins


def _bool(name: str, default: str = "false") -> bool:
    return os.environ.get(name, default).strip().lower() in {"1", "true", "yes"}


class EnvironmentOptions(Enum):
    DEVELOPMENT = 1
    STAGING = 2
    PRODUCTION = 4

    @classmethod
    def get(cls, env: str) -> "EnvironmentOptions":
        for option in cls:
            if option.name.lower() == env.lower():
                return option
        raise ValueError(f"Invalid environment option: {env}")


class EnvironmentSettings(BaseModel):
    ENVIRONMENT: EnvironmentOptions = EnvironmentOptions.get(os.environ.get("ENVIRONMENT", "development"))


class DatabaseSettings(BaseModel):
    DATABASE_POOL_RECYCLE: int = int(os.environ.get("DATABASE_POOL_RECYCLE", 300))
    DATABASE_POOL_SIZE: int = int(os.environ.get("DATABASE_POOL_SIZE", 5))
    DATABASE_POOL_OVERFLOW: int = int(os.environ.get("DATABASE_POOL_OVERFLOW", 10))
    DATABASE_POOL_TIMEOUT: int = int(os.environ.get("DATABASE_POOL_TIMEOUT", 30))


class BaseConfig(EnvironmentSettings, DatabaseSettings):
    JWT_SECRET: str = os.environ.get("JWT_SECRET", "dev-secret-change-me")
    ALGORITHM: str = os.environ.get("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    REFRESH_TOKEN_EXPIRE_MINUTES: int = int(os.environ.get("REFRESH_TOKEN_EXPIRE_MINUTES", str(60 * 24 * 14)))
    CORS_ALLOWED_ORIGINS: list[str] = _parse_cors_origins(include_dev_defaults=False)
    PLATFORM_COMMISSION_PERCENT: float = float(os.environ.get("PLATFORM_COMMISSION_PERCENT", "10"))
    ALLOW_DEV_WALLET_TOPUP: bool = False

    def get_environment(self) -> "BaseConfig":
        if self.ENVIRONMENT == EnvironmentOptions.STAGING:
            return StagingConfig()
        if self.ENVIRONMENT == EnvironmentOptions.PRODUCTION:
            return ProdConfig()
        return DevConfig()


class DevConfig(BaseConfig):
    DATABASE_URL: str = os.environ.get("DEVELOPMENT_DATABASE_URL", "")
    CORS_ALLOWED_ORIGINS: list[str] = _parse_cors_origins(include_dev_defaults=True)
    ALLOW_DEV_WALLET_TOPUP: bool = _bool("ALLOW_DEV_WALLET_TOPUP", "true")


class StagingConfig(BaseConfig):
    DATABASE_URL: str = os.environ.get("STAGING_DATABASE_URL", "")


class ProdConfig(BaseConfig):
    DATABASE_URL: str = os.environ.get("PRODUCTION_DATABASE_URL", "")


MySettings = BaseConfig().get_environment()

if MySettings.ENVIRONMENT != EnvironmentOptions.DEVELOPMENT and MySettings.JWT_SECRET == "dev-secret-change-me":
    raise ValueError("JWT_SECRET must be set outside development")
