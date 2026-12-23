from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import MySettings

if not MySettings.DATABASE_URL:
    raise ValueError(f"Set {MySettings.ENVIRONMENT.name}_DATABASE_URL")

_engine_kwargs: dict = {"future": True, "pool_pre_ping": True, "echo": False}
if not MySettings.DATABASE_URL.startswith("sqlite"):
    _engine_kwargs.update(
        pool_size=MySettings.DATABASE_POOL_SIZE,
        max_overflow=MySettings.DATABASE_POOL_OVERFLOW,
        pool_recycle=MySettings.DATABASE_POOL_RECYCLE,
        pool_timeout=MySettings.DATABASE_POOL_TIMEOUT,
    )

async_engine = create_async_engine(MySettings.DATABASE_URL, **_engine_kwargs)

async_session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
    async_engine, autoflush=False, expire_on_commit=False, class_=AsyncSession
)
