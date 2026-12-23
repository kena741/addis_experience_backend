from __future__ import annotations

from uuid import UUID

from sqlalchemy import delete, func, or_, select, update

from app.core.domain.user.entities import AddressEntity, FavouriteEntity, UserEntity, UserRole
from app.core.domain.user.protocols import (
    AddressRepositoryInterface,
    FavouriteRepositoryInterface,
    UserRepositoryInterface,
)
from app.persistence.sqlalchemy.repository_imp._base import SessionRepository


class UserRepositoryImp(SessionRepository, UserRepositoryInterface):
    async def create(self, user: UserEntity) -> UserEntity:
        return await self._add(user)

    async def find_by_id(self, user_id: UUID) -> UserEntity | None:
        return await self.db_session.get(UserEntity, user_id)

    async def find_by_ids(self, user_ids: list[UUID]) -> list[UserEntity]:
        if not user_ids:
            return []
        result = await self.db_session.execute(select(UserEntity).where(UserEntity.id.in_(set(user_ids))))
        return list(result.scalars().all())

    async def find_by_email(self, email: str) -> UserEntity | None:
        result = await self.db_session.execute(
            select(UserEntity).where(func.lower(UserEntity.email) == email.lower())
        )
        return result.scalar_one_or_none()

    async def find_by_phone(self, phone: str) -> UserEntity | None:
        result = await self.db_session.execute(select(UserEntity).where(UserEntity.phone == phone))
        return result.scalar_one_or_none()

    async def update(self, user: UserEntity) -> UserEntity:
        return await self._save(user)

    async def list(
        self, *, role: UserRole | None, q: str | None, limit: int, offset: int
    ) -> tuple[list[UserEntity], int]:
        stmt = select(UserEntity)
        if role:
            stmt = stmt.where(UserEntity.role == role)
        if q:
            like = f"%{q.lower()}%"
            stmt = stmt.where(
                or_(
                    func.lower(UserEntity.first_name).like(like),
                    func.lower(UserEntity.last_name).like(like),
                    func.lower(UserEntity.email).like(like),
                    UserEntity.phone.like(like),
                )
            )
        total = await self.db_session.scalar(select(func.count()).select_from(stmt.subquery()))
        result = await self.db_session.execute(
            stmt.order_by(UserEntity.created_at.desc()).limit(limit).offset(offset)
        )
        return list(result.scalars().all()), int(total or 0)

    async def count_by_role(self) -> dict[str, int]:
        result = await self.db_session.execute(select(UserEntity.role, func.count()).group_by(UserEntity.role))
        return {str(role): int(count) for role, count in result.all()}


class AddressRepositoryImp(SessionRepository, AddressRepositoryInterface):
    async def create(self, address: AddressEntity) -> AddressEntity:
        return await self._add(address)

    async def get_by_id(self, address_id: UUID) -> AddressEntity | None:
        return await self.db_session.get(AddressEntity, address_id)

    async def list_for_user(self, user_id: UUID) -> list[AddressEntity]:
        result = await self.db_session.execute(
            select(AddressEntity)
            .where(AddressEntity.user_id == user_id)
            .order_by(AddressEntity.is_default.desc(), AddressEntity.created_at)
        )
        return list(result.scalars().all())

    async def update(self, address: AddressEntity) -> AddressEntity:
        return await self._save(address)

    async def delete(self, address: AddressEntity) -> None:
        await self._remove(address)

    async def clear_default(self, user_id: UUID) -> None:
        await self.db_session.execute(
            update(AddressEntity)
            .where(AddressEntity.user_id == user_id, AddressEntity.is_default.is_(True))
            .values(is_default=False)
            .execution_options(synchronize_session="fetch")
        )


class FavouriteRepositoryImp(SessionRepository, FavouriteRepositoryInterface):
    async def get(self, user_id: UUID, experience_id: UUID) -> FavouriteEntity | None:
        result = await self.db_session.execute(
            select(FavouriteEntity).where(
                FavouriteEntity.user_id == user_id, FavouriteEntity.experience_id == experience_id
            )
        )
        return result.scalar_one_or_none()

    async def add(self, favourite: FavouriteEntity) -> FavouriteEntity:
        return await self._add(favourite)

    async def delete(self, favourite: FavouriteEntity) -> None:
        await self.db_session.execute(delete(FavouriteEntity).where(FavouriteEntity.id == favourite.id))

    async def list_experience_ids(self, user_id: UUID) -> list[UUID]:
        result = await self.db_session.execute(
            select(FavouriteEntity.experience_id)
            .where(FavouriteEntity.user_id == user_id)
            .order_by(FavouriteEntity.created_at.desc())
        )
        return list(result.scalars().all())
