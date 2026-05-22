from datetime import datetime
from typing import Optional
from tabernacleorm import Model, StringField, DateTimeField, BooleanField

class VerificationCode(Model):
    """
    Armazena códigos de verificação para E-mail e SMS.
    """
    email: Optional[str] = StringField(index=True, required=False, nullable=True, default=None)
    phone: Optional[str] = StringField(index=True, required=False, nullable=True, default=None)
    code: str = StringField(index=True)
    expires_at: datetime = DateTimeField()
    used: bool = BooleanField(default=False)
    
    # Campos de auditoria
    is_active: bool = BooleanField(default=True)
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)

    class Meta:
        collection = "verification_codes"
        table = "verification_codes"
