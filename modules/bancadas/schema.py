from pydantic import BaseModel, EmailStr
from typing import Optional, List, Dict, Union
from datetime import datetime


class UserBase(BaseModel):
    username: str
    email: EmailStr
    full_name: str
    bio: Optional[str] = None
    phone: Optional[str] = None
    profile_pic: Optional[str] = None
    cover_pic: Optional[str] = None
    social_links: Optional[dict] = {}
    professional_contacts: Optional[dict] = {}

    class Config:
        from_attributes = True

class CategoryBase(BaseModel):
    name: str
    icon: Optional[str] = None
    is_active: bool = True

class CategoryCreate(CategoryBase):
    pass

class CategoryResponse(CategoryBase):
    id: str
    
    class Config:
        from_attributes = True

class BancadaBase(BaseModel):
    name: str
    slug: Optional[str] = None # Agora gerado automaticamente se omitido
    description: Optional[str] = ""
    category_id: str
    owner_id: Optional[str] = None # Preenchido automaticamente na criação
    logo: Optional[str] = None
    cover: Optional[str] = None
    contacts: Optional[List[dict]] = []
    social_links: Optional[dict] = {}

class BancadaCreate(BancadaBase):
    pass

class BancadaUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    logo: Optional[str] = None
    cover: Optional[str] = None
    contacts: Optional[dict] = None
    social_links: Optional[dict] = None
    is_active: Optional[bool] = None

class BancadaResponse(BaseModel):
    id: str
    name: str
    slug: str
    description: Optional[str] = ""
    category_id: str
    category: Optional[CategoryResponse] = None # Populado
    owner_id: str
    owner: Optional[UserBase] = None # Populado
    logo: Optional[str] = None
    cover: Optional[str] = None
    contacts: Optional[Union[List[dict], dict]] = []
    social_links: Optional[dict] = {}
    is_verified: bool = False
    is_active: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class BancadaMemberBase(BaseModel):
    user_id: str
    role: str # OWNER, ADMIN, MEMBER

class AddMemberByEmailRequest(BaseModel):
    """Schema para adicionar membro por email"""
    usuario_email: str
    role: str = "MEMBER" # OWNER, ADMIN, MEMBER

class BancadaMemberResponse(BaseModel):
    id: str
    bancada_id: str
    user_id: Optional[UserBase] = None  # Objeto completo do usuário
    role: str
    created_at: datetime

    class Config:
        from_attributes = True

class BancadaAddressBase(BaseModel):
    name: str
    description: str

class BancadaAddressCreate(BancadaAddressBase):
    pass

class BancadaAddressResponse(BaseModel):
    id: str
    bancada_id: str  # ID da bancada
    name: str
    description: str
    
    class Config:
        from_attributes = True
from modules.users.schema import UserResponse

class BancadaInvitationResponse(BaseModel):
    id: str
    bancada_id: str
    user_id: UserResponse
    role: str
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class BancadaMetricsResponse(BaseModel):
    views_count: int
    products_count: int
    followers_count: int
    purchases_count: int
    total_revenue: float

class BancadaDetailResponse(BaseModel):
    bancada: BancadaResponse
    role: Optional[str] = None

class WithdrawalMethodCreate(BaseModel):
    bank_name: str
    account_number: str
    iban: str
    holder_name: str

class WithdrawalMethodResponse(WithdrawalMethodCreate):
    id: str
    bancada_id: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class WithdrawalRequestCreate(BaseModel):
    method_id: str
    amount: float

class WithdrawalRequestResponse(BaseModel):
    id: str
    bancada_id: str
    wallet_id: str
    method_id: Union[str, WithdrawalMethodResponse] # Populado
    amount: float
    status: str
    notes: Optional[str] = None
    created_at: datetime
    processed_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class AddDeliveryPersonRequest(BaseModel):
    """Schema para adicionar entregador por email ou ID"""
    user_identifier: str # Email ou ID

class BancadaDeliveryPersonResponse(BaseModel):
    id: str
    user: UserBase
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
