from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from app.core.domain.commons.entities import BaseEntity


class TxnDirection(StrEnum):
    CREDIT = "credit"
    DEBIT = "debit"


class TxnKind(StrEnum):
    TOP_UP = "top_up"
    BOOKING_PAYMENT = "booking_payment"
    REFUND = "refund"
    PAYOUT = "payout"
    ADJUSTMENT = "adjustment"


@dataclass(kw_only=True)
class WalletEntity(BaseEntity):
    user_id: UUID
    balance: Decimal = Decimal("0")


@dataclass(kw_only=True)
class WalletTransactionEntity(BaseEntity):
    user_id: UUID
    title: str
    amount: Decimal
    direction: TxnDirection
    kind: TxnKind
    balance_after: Decimal
    booking_id: UUID | None = None
