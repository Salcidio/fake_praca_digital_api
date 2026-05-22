from datetime import datetime
from tabernacleorm import Model, Field, DateTimeField, BooleanField, StringField
from typing import Optional

class BaseSchema(Model):
    """
    Modelo base para todas as entidades do sistema.
    Contém campos de auditoria e status.
    """
    is_active: bool = BooleanField(default=True)
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)

    class Config:
        # Configurações específicas do TabernacleORM podem entrar aqui
        pass
