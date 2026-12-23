from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.core.domain.wallet.entities import WalletEntity, WalletTransactionEntity
from app.core.domain.wallet.protocols import WalletRepositoryInterface
from app.persistence.sqlalchemy.models.wallet_models import WalletTable
from app.persistence.sqlalchemy.repository_imp._base import SessionRepository
from uuid import uuid4


class WalletRepositoryImp(SessionRepository, WalletRepositoryInterface):
    async def get_or_create(self, user_id: UUID, *, for_update: bool = False) -> WalletEntity:
        stmt = select(WalletEntity).where(WalletEntity.user_id == user_id)
        if for_update:
            stmt = stmt.with_for_update()
        wallet = (await self.db_session.execute(stmt)).scalar_one_or_none()
        if wallet:
            return wallet
        if self.db_session.bind.dialect.name == "postgresql":
            # Two concurrent first payments must not both create a wallet.
            await self.db_session.execute(
                pg_insert(WalletTable)
                .values(id=uuid4(), user_id=user_id, balance=0)
                .on_conflict_do_nothing(index_elements=["user_id"])
            )
            return (await self.db_session.execute(stmt)).scalar_one()
        return await self._add(WalletEntity(user_id=user_id))

    async def update(self, wallet: WalletEntity) -> WalletEntity:
        return await self._save(wallet)

    async def add_transaction(self, txn: WalletTransactionEntity) -> WalletTransactionEntity:
        return await self._add(txn)

    async def list_transactions(
        self, user_id: UUID, *, limit: int, offset: int
    ) -> tuple[list[WalletTransactionEntity], int]:
        stmt = select(WalletTransactionEntity).where(WalletTransactionEntity.user_id == user_id)
        total = await self.db_session.scalar(select(func.count()).select_from(stmt.subquery()))
        result = await self.db_session.execute(
            stmt.order_by(WalletTransactionEntity.created_at.desc()).limit(limit).offset(offset)
        )
        return list(result.scalars().all()), int(total or 0)
