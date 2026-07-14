from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.category import CategoryStatus
from app.schemas.types import StrId


class CategoryBase(BaseModel):
    name: str
    description: str | None = None
    image_url: str | None = None
    parent_id: StrId | None = None


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    image_url: str | None = None
    parent_id: StrId | None = None
    status: CategoryStatus | None = Field(
        None,
        description="Category status. Select one: ACTIVE or DISABLED.",
        examples=["ACTIVE"],
    )


class CategoryOut(CategoryBase):
    model_config = ConfigDict(from_attributes=True)
    id: StrId
    status: CategoryStatus
    created_at: datetime
    updated_at: datetime
