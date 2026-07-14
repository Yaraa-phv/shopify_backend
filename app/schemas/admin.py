from decimal import Decimal

from pydantic import BaseModel

from app.schemas.types import StrId


class DashboardOut(BaseModel):
    total_revenue: Decimal
    total_orders: int
    total_customers: int
    average_order_value: Decimal


class RevenuePoint(BaseModel):
    period: str
    revenue: Decimal


class TopProductOut(BaseModel):
    product_id: StrId
    name: str
    units_sold: int
    revenue: Decimal


class ConversionRateOut(BaseModel):
    visitors: int
    orders: int
    conversion_rate: float


class SettingOut(BaseModel):
    key: str
    value: str


class SettingUpdate(BaseModel):
    value: str
