from tabernacleorm import Model, StringField, DateTimeField, ForeignKey, BooleanField, JSONField
from datetime import datetime
from typing import Optional

class Chat(Model):
    """
    Representa uma conversa entre um Cliente (User) e uma Bancada.
    """
    cliente_id: str = ForeignKey(to="users", on_delete="CASCADE")
    bancada_id: str = ForeignKey(to="bancadas", on_delete="CASCADE")
    
    last_message_at: datetime = DateTimeField(auto_now_add=True, default=None)
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    
    # Campos para respostas
    cliente: Optional[dict] = JSONField(nullable=True, default=None)
    bancada: Optional[dict] = JSONField(nullable=True, default=None)
    last_message: Optional[dict] = JSONField(nullable=True, default=None)
    unread_count: Optional[int] = JSONField(nullable=True, default=0)

    class Meta:
        collection = "chats"
        table = "chats"

class Message(Model):
    """
    Representa uma mensagem numa conversa (Chat).
    Pode ser associada a um Story se a mensagem for uma resposta a esse Story.
    """
    chat_id: str = ForeignKey(to="chats", on_delete="CASCADE")
    
    # Identifica quem enviou. Se sender_type=USER, sender_id é users. Se sender_type=MEMBER, sender_id é bancada_members.
    sender_id: str = StringField()
    sender_type: str = StringField(default="USER") # "USER" ou "MEMBER"
    
    # Conteúdo da mensagem
    text: str = StringField()
    media_url: Optional[str] = StringField(nullable=True, default=None)
    
    # Se originou de um story
    story_id: Optional[str] = ForeignKey(to="stories", on_delete="SET_NULL", nullable=True)
    
    is_read: bool = BooleanField(default=False)
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    
    # Dados populados dinamicamente
    sender_data: Optional[dict] = JSONField(nullable=True, default=None)
    story_data: Optional[dict] = JSONField(nullable=True, default=None)

    class Meta:
        collection = "messages"
        table = "messages"
