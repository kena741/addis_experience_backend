"""Load the starter categories and coupons from the customer app's mock data.

    uv run python -m scripts.seed
Safe to run more than once: existing rows are left alone.
"""

import asyncio
from datetime import datetime, timezone
from decimal import Decimal

from app.core.domain.category.entities import CategoryEntity
from app.core.domain.coupon.entities import CouponEntity
from app.persistence.sqlalchemy.dependencies import get_db
from app.persistence.sqlalchemy.map_registry import init_mapper
from app.persistence.sqlalchemy.repository_imp.category_repository import CategoryRepositoryImp
from app.persistence.sqlalchemy.repository_imp.coupon_repository import CouponRepositoryImp

CATEGORIES = [
    ("City Tours", "location_city_rounded", "#FFF3DC", ["Walking tour", "Bus tour", "Night tour"]),
    ("Food & Coffee", "coffee_rounded", "#FFF2E0", ["Coffee ceremony", "Food tasting", "Cooking class"]),
    ("Culture", "museum_rounded", "#E6F0FB", ["Museums", "Churches", "Music & dance"]),
    ("Wellness", "spa_rounded", "#F5F0FF", ["Spa", "Yoga", "Hot springs"]),
    ("Adventure", "terrain_rounded", "#FFF3DC", ["Hiking", "Horse riding", "Day trips"]),
    ("Art & Craft", "palette_rounded", "#FFF2E0", ["Painting", "Pottery", "Weaving"]),
    ("Nightlife", "nightlife_rounded", "#E6F0FB", ["Azmari bet", "Jazz", "Rooftops"]),
    ("Photography", "photo_camera_rounded", "#F5F0FF", ["Photo walk", "Portrait session"]),
]

COUPONS = [
    ("ADDIS10", "10% off your first experience", Decimal(10), datetime(2026, 12, 31, 23, 59, tzinfo=timezone.utc)),
    ("BUNA20", "20% off coffee & food experiences", Decimal(20), datetime(2027, 1, 15, 23, 59, tzinfo=timezone.utc)),
    ("WEEKEND5", "5% off weekend bookings", Decimal(5), datetime(2027, 2, 28, 23, 59, tzinfo=timezone.utc)),
]


async def main() -> None:
    init_mapper()
    async with get_db() as session:
        categories = CategoryRepositoryImp(session)
        coupons = CouponRepositoryImp(session)
        by_name = {}
        for order, (name, icon, color, subs) in enumerate(CATEGORIES):
            category = await categories.get_by_name(name)
            if not category:
                category = await categories.create(
                    CategoryEntity(name=name, icon=icon, color=color, sub_categories=subs, sort_order=order)
                )
                print(f"category  + {name}")
            by_name[name] = category
        for code, title, percent, expires in COUPONS:
            if not await coupons.get_by_code(code):
                await coupons.create(
                    CouponEntity(
                        code=code,
                        title=title,
                        percent=percent,
                        expires_at=expires,
                        category_id=by_name["Food & Coffee"].id if code == "BUNA20" else None,
                    )
                )
                print(f"coupon    + {code}")
        await session.commit()
    print("Seed complete.")


if __name__ == "__main__":
    asyncio.run(main())
