"""SQLAlchemy table definitions and imperative mappings."""

from sqlalchemy.orm import registry

from app.persistence.sqlalchemy.models.banner_models import map_banner_models
from app.persistence.sqlalchemy.models.booking_models import map_booking_models
from app.persistence.sqlalchemy.models.category_models import map_category_models
from app.persistence.sqlalchemy.models.chat_models import map_chat_models
from app.persistence.sqlalchemy.models.coupon_models import map_coupon_models
from app.persistence.sqlalchemy.models.experience_models import map_experience_models
from app.persistence.sqlalchemy.models.notification_models import map_notification_models
from app.persistence.sqlalchemy.models.provider_models import map_provider_models
from app.persistence.sqlalchemy.models.review_models import map_review_models
from app.persistence.sqlalchemy.models.user_models import map_user_models
from app.persistence.sqlalchemy.models.wallet_models import map_wallet_models


def map_models(mapper_registry: registry) -> None:
    map_user_models(mapper_registry)
    map_provider_models(mapper_registry)
    map_category_models(mapper_registry)
    map_experience_models(mapper_registry)
    map_booking_models(mapper_registry)
    map_review_models(mapper_registry)
    map_coupon_models(mapper_registry)
    map_wallet_models(mapper_registry)
    map_chat_models(mapper_registry)
    map_notification_models(mapper_registry)
    map_banner_models(mapper_registry)
