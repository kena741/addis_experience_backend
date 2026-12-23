import sqlalchemy as sa
from sqlalchemy import CheckConstraint, Column, ForeignKey, String, Table
from sqlalchemy.orm import registry

from app.core.domain.wallet.entities import TxnDirection, TxnKind, WalletEntity, WalletTransactionEntity
from app.persistence.sqlalchemy.map_registry import MapperRegistry
from app.persistence.sqlalchemy.models._types import enum_column, money, timestamps, uuid_pk

WalletTable = Table(
    "wallets",
    MapperRegistry.metadata,
    uuid_pk(),
    Column("user_id", sa.Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
    Column("balance", money(), nullable=False, server_default="0"),
    *timestamps(),
    CheckConstraint("balance >= 0", name="ck_wallet_balance_non_negative"),
)

WalletTransactionTable = Table(
    "wallet_transactions",
    MapperRegistry.metadata,
    uuid_pk(),
    Column("user_id", sa.Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("title", String(200), nullable=False),
    Column("amount", money(), nullable=False),
    Column("direction", enum_column(TxnDirection, "txn_direction"), nullable=False),
    Column("kind", enum_column(TxnKind, "txn_kind"), nullable=False),
    Column("balance_after", money(), nullable=False),
    Column("booking_id", sa.Uuid, ForeignKey("bookings.id", ondelete="SET NULL"), nullable=True),
    *timestamps(),
)


def map_wallet_models(mapper_registry: registry) -> None:
    mapper_registry.map_imperatively(WalletEntity, WalletTable)
    mapper_registry.map_imperatively(WalletTransactionEntity, WalletTransactionTable)
