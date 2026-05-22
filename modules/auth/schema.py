from pydantic import BaseModel, EmailStr
from typing import Optional

class LoginRequest(BaseModel):
    identifier: str  # Email ou telefone
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class RefreshRequest(BaseModel):
    refresh_token: str

class ResetPasswordRequest(BaseModel):
    email: EmailStr
    code: str
    new_password: str

class VerifyNumberRequest(BaseModel):
    phone: str

class VerifyMailRequest(BaseModel):
    email: EmailStr

class ConfirmCodeRequest(BaseModel):
    code: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None

class TokenValidation(BaseModel):
    token: str

class GoogleLoginRequest(BaseModel):
    credential: str  # O ID Token enviado pelo Google Frontend

