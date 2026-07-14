from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from app.models.item import ProductStatus
from app.schemas.types import StrId


class ProductSort(str, Enum):
    NEWEST = "newest"
    PRICE_ASC = "price_asc"
    PRICE_DESC = "price_desc"


# --- Product Images ---

class ProductImageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: StrId
    image_url: str
    sort_order: int
    is_primary: bool


# --- Product Variants ---

class VariantBase(BaseModel):
    sku: str
    color: str | None = None
    size: str | None = None
    additional_price: Decimal = Decimal("0")
    stock: int = 0


class VariantCreate(VariantBase):
    pass


class VariantUpdate(BaseModel):
    sku: str | None = None
    color: str | None = None
    size: str | None = None
    additional_price: Decimal | None = None
    stock: int | None = None


class VariantOut(VariantBase):
    model_config = ConfigDict(from_attributes=True)
    id: StrId
    product_id: StrId
    created_at: datetime


# --- Reviews ---

class ReviewCreate(BaseModel):
    rating: int = Field(ge=1, le=5, description="Star rating from 1 to 5", examples=[5])
    title: str | None = Field(None, description="Short review title (optional)")
    comment: str | None = Field(None, description="Review text (optional)")


class ReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: StrId
    product_id: StrId
    user_id: StrId
    rating: int
    title: str | None = None
    comment: str | None = None
    created_at: datetime


# --- Products ---

class ProductBase(BaseModel):
    name: str
    description: str | None = None
    category_id: str
    price: Decimal = Field(alias="base_price")
    stock: int = 0
    weight: Decimal | None = None

    model_config = ConfigDict(populate_by_name=True)


class ProductCreate(BaseModel):
    name: str
    description: str | None = None
    categoryId: str
    price: Decimal
    stock: int = 0
    weight: Decimal | None = None
    sku: str


class ProductUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    categoryId: str | None = None
    price: Decimal | None = None
    stock: int | None = None
    weight: Decimal | None = None
    thumbnail: str | None = None


class ProductStatusUpdate(BaseModel):
    status: ProductStatus = Field(
        ...,
        description="Product visibility. Select one: ACTIVE, DRAFT, or DISABLED.",
        examples=["ACTIVE"],
    )


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: StrId
    category_id: StrId
    name: str
    description: str | None = None
    sku: str
    base_price: Decimal
    stock: int
    weight: Decimal | None = None
    thumbnail: str | None = None
    status: ProductStatus
    created_at: datetime
    updated_at: datetime


class ProductDetailOut(ProductOut):
    images: list[ProductImageOut] = []
    variants: list[VariantOut] = []


class PaginatedProducts(BaseModel):
    items: list[ProductOut]
    page: int
    limit: int
    total: int
