from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Union
from modules.products.schema import ProductResponse

class WishlistCreate(BaseModel):
    product_id: str

class WishlistResponse(BaseModel):
    id: str
    user_id: str
    product_id: Union[str, ProductResponse]
    created_at: datetime

    class Config:
        from_attributes = True
