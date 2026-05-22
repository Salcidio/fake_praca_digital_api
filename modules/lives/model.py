from datetime import datetime
from typing import Optional, List
from tabernacleorm import Model, StringField, DateTimeField, ForeignKey, JSONField, TextField, IntegerField
from enum import Enum

class LiveStatus(str, Enum):
    CREATED = "CREATED"
    LIVE = "LIVE"
    FINISHED = "FINISHED"
    CANCELLED = "CANCELLED"

class IngestType(str, Enum):
    BROWSER = "BROWSER"
    OBS = "OBS"
    RTMP = "RTMP"
    HYBRID = "HYBRID"


class PlaybackProtocol(str, Enum):
    WEBRTC = "WEBRTC"
    HLS = "HLS"

class Live(Model):
    """
    Representa uma transmissão ao vivo.
    """
    bancada_id: str = ForeignKey(to="bancadas", on_delete="CASCADE")
    member_id: str = ForeignKey(to="bancada_members", on_delete="CASCADE")
    titulo: str = StringField(index=True)
    legenda: Optional[str] = TextField(nullable=True, default="")
    status: str = StringField(default=LiveStatus.CREATED)
    ingest_type: str = StringField(default=IngestType.BROWSER)
    playback_protocol: str = StringField(default=PlaybackProtocol.WEBRTC)
    stream_key: Optional[str] = StringField(nullable=True, default=None)

    
    # Horários
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    started_at: Optional[datetime] = DateTimeField(nullable=True, default=None)
    ended_at: Optional[datetime] = DateTimeField(default=None)
    recording_url: Optional[str] = StringField(default=None)
    
    class Meta:
        collection = "lives"
        table = "lives"

class LiveProduct(Model):
    """
    Relaciona produtos à uma live (Produtos Promocionais).
    """
    live_id: str = ForeignKey(to="lives", on_delete="CASCADE")
    produto_id: str = ForeignKey(to="products", on_delete="CASCADE")
    
    class Meta:
        collection = "live_produtos"
        table = "live_produtos"

class LiveMessage(Model):
    """
    Histórico de mensagens do chat da live.
    """
    live_id: str = ForeignKey(to="lives", on_delete="CASCADE")
    user_id: str = ForeignKey(to="users", on_delete="CASCADE")
    content: str = TextField()
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)

    class Meta:
        collection = "live_messages"
        table = "live_messages"

class LiveReaction(Model):
    """
    Reações de 'stars' ou curtidas em tempo real.
    """
    live_id: str = ForeignKey(to="lives", on_delete="CASCADE")
    user_id: str = ForeignKey(to="users", on_delete="CASCADE")
    reaction_type: str = StringField(default="STAR")
    count: int = IntegerField(default=1)
    
    class Meta:
        collection = "live_reactions"
        table = "live_reactions"

