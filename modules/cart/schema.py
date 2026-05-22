from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from modules.products.schema import ProductResponse

class CartItemInput(BaseModel):
    produtoId: str
    quantidade: int

class AddToCartInput(BaseModel):
    produtoId: str
    quantidade: int = 1

class CartUpdate(BaseModel):
    items: List[CartItemInput]
    total: float

class CartItemResponse(BaseModel):
    product: ProductResponse
    quantidade: int

class CartResponse(BaseModel):
    user_id: str
    items: List[CartItemResponse]
    total: float
    updated_at: datetime

    class Config:
        from_attributes = True
