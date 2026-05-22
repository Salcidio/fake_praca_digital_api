from pydantic import BaseModel, Field
from datetime import datetime
from .model import LiveStatus, IngestType, PlaybackProtocol
from modules.products.schema import ProductResponse
from modules.bancadas.schema import BancadaMemberResponse
from typing import Optional, List, Union, Any

class BancadaInfo(BaseModel):
    id: str
    name: str
    logo: Optional[str] = None
    slug: Optional[str] = None

class LiveBase(BaseModel):
    bancadaId: Union[str, Any] = Field(..., alias="bancada_id")
    memberId: Union[str, Any] = Field(..., alias="member_id")
    titulo: str
    legenda: Optional[str] = ""
    ingest_type: Optional[IngestType] = Field(IngestType.BROWSER, alias="ingestMode")
    playback_protocol: Optional[PlaybackProtocol] = PlaybackProtocol.WEBRTC

    class Config:
        populate_by_name = True
        from_attributes = True

class LiveCreate(LiveBase):
    produtos: Optional[List[str]] = []

class LiveResponse(LiveBase):
    id: str = Field(..., alias="liveId")
    status: LiveStatus
    stream_key: Optional[str] = Field(None, alias="streamKey")
    created_at: datetime
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    produtos: List[ProductResponse] = []
    bancada: Optional[BancadaInfo] = None
    member: Optional[BancadaMemberResponse] = None
    recording_url: Optional[str] = Field(None, alias="recordingUrl")




class LivePlayback(BaseModel):
    protocol: PlaybackProtocol
    room: Optional[str] = None
    token: Optional[str] = None
    url: Optional[str] = None

class StreamKeyValidation(BaseModel):
    stream_key: str

class LiveStatusUpdate(BaseModel):
    liveId: str
    event: str
    metadata: Optional[dict] = {}

class MessageCreate(BaseModel):
    content: str

class MessageResponse(BaseModel):
    id: str
    userId: str = Field(..., alias="user_id")
    content: str
    created_at: datetime

    class Config:
        populate_by_name = True
        from_attributes = True

class ReactionCreate(BaseModel):
    count: Optional[int] = 1

class ReactionResponse(BaseModel):
    liveId: str = Field(..., alias="live_id")
    totalStars: int

