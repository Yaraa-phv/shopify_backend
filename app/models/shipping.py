import uuid
import enum
from datetime import datetime

from sqlalchemy import String, ForeignKey, Numeric, Integer, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, str_enum


def gen_uuid() -> str:
    return str(uuid.uuid4())


class ShipmentStatus(str, enum.Enum):
    PREPARING = "Preparing"
    SHIPPED = "Shipped"
    IN_TRANSIT = "In Transit"
    DELIVERED = "Delivered"


class ShippingMethod(Base):
    __tablename__ = "shipping_methods"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    price: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    estimated_days: Mapped[int] = mapped_column(Integer, nullable=False)

    shipments: Mapped[list["Shipment"]] = relationship(back_populates="shipping_method")


class Shipment(Base):
    __tablename__ = "shipments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id"), unique=True, nullable=False)
    shipping_method_id: Mapped[str] = mapped_column(
        ForeignKey("shipping_methods.id"), nullable=False
    )

    tracking_number: Mapped[str | None] = mapped_column(String(150), nullable=True)
    status: Mapped[ShipmentStatus] = mapped_column(
        str_enum(ShipmentStatus), default=ShipmentStatus.PREPARING
    )
    shipped_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    order: Mapped["Order"] = relationship(back_populates="shipment")
    shipping_method: Mapped["ShippingMethod"] = relationship(back_populates="shipments")
