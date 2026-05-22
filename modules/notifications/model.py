from datetime import datetime
from typing import Optional
from tabernacleorm import Model, StringField, BooleanField, DateTimeField, TextField, ForeignKey, JSONField

class Notification(Model):
    """
    Representa uma notificação para um usuário.
    """
    user_id: str = ForeignKey(to="users", on_delete="CASCADE")
    titulo: str = StringField()
    descricao: str = TextField()
    link: Optional[str] = StringField(nullable=True, default=None)
    type: str = StringField(index=True) # Ex: "bancada", "system", "payment"
    payload: Optional[dict] = JSONField(default={})
    read: bool = BooleanField(default=False)
    
    # Auditoria
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)
    
    class Meta:
        collection = "notifications"
        table = "notifications"
