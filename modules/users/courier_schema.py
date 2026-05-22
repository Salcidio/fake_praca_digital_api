from pydantic import BaseModel
from typing import Optional, Dict
from datetime import datetime

class CourierProfileCreate(BaseModel):
    license_number: Optional[str] = None
    vehicle_type: str = "MOTO"
    vehicle_model:Optional[str] = None
    documents: Optional[Dict] = {}

class CourierProfileUpdate(BaseModel):
    license_number: Optional[str] = None
    vehicle_type: Optional[str] = None
    documents: Optional[Dict] = None
    is_online: Optional[bool] = None

class CourierProfileResponse(BaseModel):
    id: str
    user_id: str
    license_number: Optional[str]
    vehicle_type: str
    documents: Dict
    status: str
    is_online: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class BancadaCourierInvitationResponse(BaseModel):
    id: str
    bancada_id: str
    user_id: str
    status: str
    is_active: bool
    created_at: datetime
    
    # Pode expandir para incluir detalhes da bancada
    bancada_name: Optional[str] = None
