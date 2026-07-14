from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, computed_field

from app.schemas.types import StrId


class CartItemAdd(BaseModel):
    productId: str
    variantId: str
    quantity: int = 1


class CartItemUpdate(BaseModel):
    quantity: int


class CartItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: StrId
    variant_id: StrId
    quantity: int
    price: Decimal
    subtotal: Decimal
    created_at: datetime


class CartOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: StrId
    user_id: StrId
    items: list[CartItemOut] = []
    updated_at: datetime

    @computed_field
    @property
    def total(self) -> Decimal:
        return sum((item.subtotal for item in self.items), Decimal("0"))



class ApplyPromoRequest(BaseModel):
    promoCode: str


class ApplyPromoResponse(BaseModel):
    valid: bool
    discount: Decimal
    message: str
