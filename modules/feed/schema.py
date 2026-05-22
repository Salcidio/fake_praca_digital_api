from pydantic import BaseModel
from typing import List, Any, Dict
from datetime import datetime

class FeedPagination(BaseModel):
    total: int
    page: int
    size: int
    has_more: bool

class FeedItem(BaseModel):
    type: str # STORY_GROUP ou PRODUCT
    score: int
    created_at: datetime
    data: Any

class FeedResponse(BaseModel):
    items: List[FeedItem]
    pagination: FeedPagination
