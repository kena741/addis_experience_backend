from __future__ import annotations

from typing import Generic, TypeVar
from uuid import UUID

from app.core.domain.wallet.entities import WalletEntity, WalletTransactionEntity

SessionType = TypeVar("SessionType")


class WalletRepositoryInterface(Generic[SessionType]):
    async def get_or_create(self, user_id: UUID, *, for_update: bool = False) -> WalletEntity: ...
    async def update(self, wallet: WalletEntity) -> WalletEntity: ...
    async def add_transaction(self, txn: WalletTransactionEntity) -> WalletTransactionEntity: ...
    async def list_transactions(
        self, user_id: UUID, *, limit: int, offset: int
    ) -> tuple[list[WalletTransactionEntity], int]: ...
