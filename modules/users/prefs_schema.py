from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Union, Any

class UserPreferencesCreate(BaseModel):
    categoria_id: str
    peso: int

class UserPreferencesResponse(BaseModel):
    id: str
    user_id: Union[str, Any]
    categoria_id: Union[str, Any]
    peso: int
    updated_at: datetime

    class Config:
        from_attributes = True
