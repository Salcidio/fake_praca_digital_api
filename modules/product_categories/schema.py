from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class ProductCategoryBase(BaseModel):
    name: str
    icon: Optional[str] = None
    description: Optional[str] = ""
    is_active: bool = True

class ProductCategoryCreate(ProductCategoryBase):
    pass

class ProductCategoryUpdate(BaseModel):
    name: Optional[str] = None
    icon: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None

class ProductCategoryResponse(ProductCategoryBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
