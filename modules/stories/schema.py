from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List
from .model import StoryType, StoryBackground

class StoryBase(BaseModel):
    story_type: StoryType = StoryType.IMAGE
    media_url: Optional[str] = None
    text_content: Optional[str] = None
    text_background: Optional[StoryBackground] = StoryBackground.MIDNIGHT_BLACK
    is_active: bool = True

class StoryCreate(StoryBase):
    bancada_id: str
    member_id: str
    expires_at: Optional[datetime] = None

from typing import Optional, Union, Any

class StoryResponse(StoryBase):
    id: str
    bancada_id: Union[str, Any]
    member_id: Union[str, Any]
    view_count: int
    stars: List[str] = []
    has_starred: Optional[bool] = False
    expires_at: datetime
    created_at: datetime

    class Config:
        from_attributes = True

class BancadaInStories(BaseModel):
    id: str
    name: str
    slug: str
    logo: Optional[str] = None
    stories: List[StoryResponse] = []

class GroupedStoriesResponse(BaseModel):
    Bancada: BancadaInStories
