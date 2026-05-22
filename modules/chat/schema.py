from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List, Any

# ==========================================
# Message Schemas
# ==========================================

class MessageCreateRequest(BaseModel):
    text: str = ""
    media_url: Optional[str] = None
    story_id: Optional[str] = None

class MessageResponse(BaseModel):
    id: str
    chat_id: str
    sender_id: str
    sender_type: str # "USER" ou "MEMBER"
    text: str
    media_url: Optional[str] = None
    story_id: Optional[str] = None
    is_read: bool
    created_at: datetime
    
    # Dados populados opcionais
    sender_data: Optional[dict] = None
    story_data: Optional[dict] = None

# ==========================================
# Chat Schemas
# ==========================================

class ChatResponse(BaseModel):
    id: str
    cliente_id: str
    bancada_id: str
    last_message_at: datetime
    created_at: datetime
    
    # Dados populados opcionais
    cliente: Optional[dict] = None
    bancada: Optional[dict] = None
    last_message: Optional[MessageResponse] = None
    unread_count: Optional[int] = 0
