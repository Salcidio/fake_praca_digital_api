from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional, List, Union

class UserBase(BaseModel):
    username: str
    email: EmailStr
    full_name: str
    phone: Optional[str] = None
    profile_pic: Optional[str] = None

class UserCreate(UserBase):
    password: str

class UserResponse(UserBase):
    id: str
    bio: Optional[str] = ""
    is_verified: bool
    is_active: bool
    is_delivery_person: bool
    created_at: datetime

    class Config:
        from_attributes = True

class UserAddressCreate(BaseModel):
    name: str
    street: str
    neighborhood: str
    city: str
    house_number: str
    complement: Optional[str] = ""
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_default: bool = False

class UserAddressResponse(UserAddressCreate):
    id: str
    user_id: Union[str, UserResponse]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class UserLogin(BaseModel):
    username: str
    password: str
