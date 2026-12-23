from sqlalchemy.orm import registry

MapperRegistry = registry()
_mapper_initialized = False


def init_mapper() -> None:
    global _mapper_initialized
    if _mapper_initialized or len(MapperRegistry.mappers) > 0:
        return
    from app.persistence.sqlalchemy.models import map_models

    map_models(MapperRegistry)
    _mapper_initialized = True
