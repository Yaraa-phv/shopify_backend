from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from app.models.order import OrderStatus
from app.models.payment import PaymentMethod, PaymentStatus
from app.schemas.types import StrId


class ShippingType(str, Enum):
    STANDARD = "standard"
    EXPRESS = "express"


class CheckoutAddressRequest(BaseModel):
    recipient: str = Field(..., description="Recipient full name", examples=["Yaraa Doe"])
    address: str = Field(..., description="Street address / address line 1", examples=["Street 123"])
    city: str = Field(..., examples=["Phnom Penh"])
    phone: str = Field(..., description="Contact phone for delivery", examples=["012345678"])
    address_line2: str | None = Field(None, description="Apartment, floor, landmark (optional)")
    state: str | None = Field(None, description="Province / state (optional)")
    postal_code: str | None = Field(None, examples=["12000"])
    country: str = Field("Cambodia", description="Destination country")


class CheckoutShippingRequest(BaseModel):
    shippingMethod: ShippingType = Field(
        ...,
        description="Select delivery speed. `standard` ≈ 5 days ($9.99), `express` ≈ 2 days ($19.99).",
        examples=["standard"],
    )


class CheckoutPaymentRequest(BaseModel):
    paymentMethod: PaymentMethod = Field(
        ...,
        description="How the customer will pay. Choose one: Card, PayPal, Bank, or Cash.",
        examples=["Card"],
    )
    paymentToken: str | None = Field(
        None,
        description=(
            "Optional payment-gateway token (e.g. Stripe `tok_...`). "
            "Not validated in this API — use null for local testing."
        ),
        examples=["tok_test_visa_4242"],
    )


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: StrId
    variant_id: StrId
    quantity: int
    unit_price: Decimal
    subtotal: Decimal


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: StrId
    order_number: str
    user_id: StrId
    subtotal: Decimal
    discount: Decimal
    shipping_fee: Decimal
    tax: Decimal
    total: Decimal
    status: OrderStatus
    created_at: datetime


class OrderDetailOut(OrderOut):
    items: list[OrderItemOut] = []


class OrderStatusUpdate(BaseModel):
    status: OrderStatus = Field(
        ...,
        description=(
            "New order status. Select one: Pending, Paid, Processing, Shipped, Delivered, Cancelled."
        ),
        examples=["Processing"],
    )


class RefundRequest(BaseModel):
    reason: str | None = Field(None, description="Optional reason for the refund / cancellation")


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: StrId
    payment_method: PaymentMethod
    amount: Decimal
    status: PaymentStatus
    transaction_id: str | None = None
    paid_at: datetime | None = None
