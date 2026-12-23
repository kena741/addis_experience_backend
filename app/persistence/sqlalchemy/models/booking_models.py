import sqlalchemy as sa
from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, String, Table, Text
from sqlalchemy.orm import registry

from app.core.domain.booking.entities import BookingEntity, BookingStatus, CancelledBy
from app.persistence.sqlalchemy.map_registry import MapperRegistry
from app.persistence.sqlalchemy.models._types import enum_column, money, timestamps, uuid_pk

BookingTable = Table(
    "bookings",
    MapperRegistry.metadata,
    uuid_pk(),
    Column("code", String(20), nullable=False, unique=True),
    Column("customer_id", sa.Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True),
    Column("provider_id", sa.Uuid, ForeignKey("providers.id", ondelete="RESTRICT"), nullable=False, index=True),
    Column("experience_id", sa.Uuid, ForeignKey("experiences.id", ondelete="RESTRICT"), nullable=False, index=True),
    Column("experience_name", String(200), nullable=False),
    Column("scheduled_date", Date, nullable=False),
    Column("time_slot", String(40), nullable=False),
    Column("address", String(500), nullable=False),
    Column("description", Text, nullable=False, server_default=""),
    Column("quantity", Integer, nullable=False, server_default="1"),
    Column("unit_price", money(), nullable=False),
    Column("subtotal", money(), nullable=False),
    Column("coupon_code", String(40), nullable=True),
    Column("coupon_discount", money(), nullable=False, server_default="0"),
    Column("total", money(), nullable=False),
    Column("prepay_percent", Integer, nullable=False, server_default="0"),
    Column("paid_amount", money(), nullable=False, server_default="0"),
    Column("status", enum_column(BookingStatus, "booking_status"), nullable=False, index=True),
    Column("start_otp", String(6), nullable=False),
    Column("reviewed", Boolean, nullable=False, server_default=sa.false()),
    Column("cancelled_by", enum_column(CancelledBy, "cancelled_by"), nullable=True),
    Column("cancel_reason", String(500), nullable=True),
    Column("accepted_at", DateTime(timezone=True), nullable=True),
    Column("started_at", DateTime(timezone=True), nullable=True),
    Column("completed_at", DateTime(timezone=True), nullable=True),
    Column("cancelled_at", DateTime(timezone=True), nullable=True),
    Column("provider_paid_out", money(), nullable=False, server_default="0"),
    *timestamps(),
)


def map_booking_models(mapper_registry: registry) -> None:
    mapper_registry.map_imperatively(BookingEntity, BookingTable)
