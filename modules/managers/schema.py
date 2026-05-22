from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime, date

# ==================== PAGINA ====================

class PaginaBase(BaseModel):
    icon: str
    titulo: str
    route: str

class PaginaCreate(PaginaBase):
    pass

class PaginaUpdate(BaseModel):
    icon: Optional[str] = None
    titulo: Optional[str] = None
    route: Optional[str] = None

class PaginaResponse(PaginaBase):
    id: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ==================== CARGO ====================

class CargoBase(BaseModel):
    titulo: str
    descricao: str

class CargoCreate(CargoBase):
    pagina_ids: List[str] = []  # IDs das páginas para associar

class CargoUpdate(BaseModel):
    titulo: Optional[str] = None
    descricao: Optional[str] = None
    pagina_ids: Optional[List[str]] = None

class CargoResponse(CargoBase):
    id: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class CargoWithPaginas(BaseModel):
    """Cargo com páginas populadas (para resposta de login)"""
    id: str
    titulo: str
    descricao: str
    paginas: List[PaginaResponse]
    
    class Config:
        from_attributes = True


# ==================== MANAGER ====================

class ManagerCreate(BaseModel):
    nome: str
    sobrenome: str
    data_nascimento: date
    email: EmailStr
    telefone: str
    password: str
    cargo_id: Optional[str] = None

class ManagerUpdate(BaseModel):
    nome: Optional[str] = None
    sobrenome: Optional[str] = None
    data_nascimento: Optional[date] = None
    email: Optional[EmailStr] = None
    telefone: Optional[str] = None
    cargo_id: Optional[str] = None
    is_active: Optional[bool] = None

class ManagerResponse(BaseModel):
    id: str
    nome: str
    sobrenome: str
    data_nascimento: date
    email: EmailStr
    telefone: str
    cargo_id: Optional[str] = None
    is_active: bool
    last_login: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ==================== AUTH ====================

class ManagerLoginRequest(BaseModel):
    identifier: str  # Email ou telefone
    password: str

class ManagerLoginResponse(BaseModel):
    """Resposta do login de manager com cargo completo e páginas"""
    id: str
    nome: str
    sobrenome: str
    email: str
    cargo_id: Optional[CargoWithPaginas] = None  # Contém o objeto completo do cargo
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

    class Config:
        populate_by_name = True

class ManagerResetPasswordRequest(BaseModel):
    email: EmailStr
    code: str
    new_password: str
