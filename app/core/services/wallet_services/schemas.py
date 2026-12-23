from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from app.core.domain.wallet.entities import TxnDirection, TxnKind
from app.core.schemas.common import Money, ORMModel


class WalletOutputSchema(ORMModel):
    balance: Money
    updated_at: datetime


class WalletTransactionOutputSchema(ORMModel):
    id: UUID
    title: str
    amount: Money
    direction: TxnDirection
    kind: TxnKind
    balance_after: Money
    booking_id: UUID | None
    created_at: datetime


class TopUpSchema(BaseModel):
    amount: Decimal = Field(gt=0, le=Decimal("100000"), decimal_places=2)


class AdjustmentSchema(BaseModel):
    amount: Decimal = Field(gt=0, decimal_places=2)
    direction: TxnDirection
    title: str = Field(default="Balance adjustment", max_length=200)
