from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.exception_handler import register_exception_handlers
from app.config import MySettings
from app.persistence.sqlalchemy.map_registry import init_mapper


def register_router(app: FastAPI) -> FastAPI:
    from app.api.v1 import api_v1_router

    app.include_router(api_v1_router)

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok", "environment": MySettings.ENVIRONMENT.name.lower()}

    return app


def create_app() -> FastAPI:
    app = FastAPI(title=f"Addis Experience - {MySettings.ENVIRONMENT.name}", version="0.1.0")

    init_mapper()
    register_router(app)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=MySettings.CORS_ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    return register_exception_handlers(app)


__all__ = ["create_app"]
