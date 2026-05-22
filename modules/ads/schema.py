from pydantic import BaseModel, field_validator
from typing import Optional, List
from datetime import datetime


# ---------------------------------------------------------------------------
# Discount nested schema
# ---------------------------------------------------------------------------

class DiscountInfo(BaseModel):
    enable: bool = False
    type: str = "percentage"  # "percentage" | "fixed"
    value: float = 0
    label: str = ""

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        allowed = {"percentage", "fixed"}
        if v not in allowed:
            raise ValueError(f"discount.type must be one of {allowed}")
        return v


# ---------------------------------------------------------------------------
# Bancada nested (read-only, populated)
# ---------------------------------------------------------------------------

class BancadaNested(BaseModel):
    id: str
    name: str
    slug: str
    logo: Optional[str] = None

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Ad CRUD schemas
# ---------------------------------------------------------------------------

class AdCreate(BaseModel):
    title: str
    description: Optional[str] = ""
    bancada_id: str
    discount: Optional[DiscountInfo] = DiscountInfo()


class AdUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    discount: Optional[DiscountInfo] = None
    is_active: Optional[bool] = None


class AdResponse(BaseModel):
    id: str
    title: str
    description: Optional[str] = ""
    background_image: Optional[str] = None
    bancada_id: str
    bancada: Optional[BancadaNested] = None   # populated on detail
    discount: Optional[DiscountInfo] = None
    is_active: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AdListResponse(BaseModel):
    items: List[AdResponse]
    total: int
    skip: int
    limit: int
    has_more: bool
