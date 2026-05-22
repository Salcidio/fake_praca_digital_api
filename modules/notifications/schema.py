from pydantic import BaseModel
from typing import Optional, Union, Dict
from datetime import datetime

# Import necessário para o populate
class UserBase(BaseModel):
    username: str
    email: str
    full_name: str
    
    class Config:
        from_attributes = True

class NotificationBase(BaseModel):
    titulo: str
    descricao: str
    link: Optional[str] = None
    type: str

class NotificationCreate(NotificationBase):
    user_id: str

class NotificationUpdate(BaseModel):
    read: Optional[bool] = None

class NotificationResponse(BaseModel):
    id: str
    user_id: Union[str, UserBase]
    titulo: str
    descricao: str
    link: Optional[str] = None
    type: str
    payload: dict = {}
    read: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
