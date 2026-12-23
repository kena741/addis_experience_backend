from decimal import Decimal
from uuid import UUID

from app.core.domain.wallet.entities import TxnDirection, TxnKind, WalletEntity, WalletTransactionEntity
from app.core.domain.wallet.exceptions import InsufficientBalanceError
from app.core.domain.wallet.protocols import WalletRepositoryInterface

_CENT = Decimal("0.01")


async def get_wallet(repo: WalletRepositoryInterface, user_id: UUID) -> WalletEntity:
    return await repo.get_or_create(user_id)


async def credit(
    repo: WalletRepositoryInterface,
    user_id: UUID,
    amount: Decimal,
    *,
    title: str,
    kind: TxnKind,
    booking_id: UUID | None = None,
) -> WalletTransactionEntity:
    amount = Decimal(amount).quantize(_CENT)
    wallet = await repo.get_or_create(user_id, for_update=True)
    wallet.balance = (wallet.balance + amount).quantize(_CENT)
    await repo.update(wallet)
    return await repo.add_transaction(
        WalletTransactionEntity(
            user_id=user_id,
            title=title,
            amount=amount,
            direction=TxnDirection.CREDIT,
            kind=kind,
            balance_after=wallet.balance,
            booking_id=booking_id,
        )
    )


async def debit(
    repo: WalletRepositoryInterface,
    user_id: UUID,
    amount: Decimal,
    *,
    title: str,
    kind: TxnKind,
    booking_id: UUID | None = None,
) -> WalletTransactionEntity:
    amount = Decimal(amount).quantize(_CENT)
    wallet = await repo.get_or_create(user_id, for_update=True)
    if wallet.balance < amount:
        raise InsufficientBalanceError(
            f"Insufficient wallet balance: {wallet.balance} ETB available, {amount} ETB needed"
        )
    wallet.balance = (wallet.balance - amount).quantize(_CENT)
    await repo.update(wallet)
    return await repo.add_transaction(
        WalletTransactionEntity(
            user_id=user_id,
            title=title,
            amount=amount,
            direction=TxnDirection.DEBIT,
            kind=kind,
            balance_after=wallet.balance,
            booking_id=booking_id,
        )
    )
