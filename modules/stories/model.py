from enum import Enum
from datetime import datetime
from tabernacleorm import Model, StringField, IntegerField, DateTimeField, ForeignKey, TextField, BooleanField, JSONField
from typing import Optional, List

class StoryType(str, Enum):
    IMAGE = "IMAGE"
    VIDEO = "VIDEO"
    TEXT = "TEXT"
    LIVE = "LIVE"

class StoryBackground(str, Enum):
    SUNSET_ORANGE = "SUNSET_ORANGE"
    OCEAN_BLUE = "OCEAN_BLUE"
    FOREST_GREEN = "FOREST_GREEN"
    ROYAL_PURPLE = "ROYAL_PURPLE"
    MIDNIGHT_BLACK = "MIDNIGHT_BLACK"
    GOLDEN_LIGHT = "GOLDEN_LIGHT"
    SKY_MORNING = "SKY_MORNING"
    ROSE_PINK = "ROSE_PINK"
    NEON_DARK = "NEON_DARK"
    MINIMAL_WHITE = "MINIMAL_WHITE"

class Story(Model):
    """
    Representa um Story na Praça Digital.
    Expira após 24 horas por padrão.
    """
    bancada_id: str = ForeignKey(to="bancadas", on_delete="CASCADE")
    story_type: str = StringField(default=StoryType.IMAGE)
    media_url: Optional[str] = StringField(nullable=True, default=None)
    text_content: Optional[str] = TextField(nullable=True, default=None)
    text_background: Optional[str] = StringField(nullable=True, default=StoryBackground.MIDNIGHT_BLACK)
    
    view_count: int = IntegerField(default=0)
    score: int = IntegerField(default=0)
    is_active: bool = BooleanField(default=True)
    member_id: str = ForeignKey(to="bancada_members", on_delete="CASCADE")
    live_id: Optional[str] = StringField(nullable=True, default=None)
    stars: List[str] = JSONField(default=[])
    
    expires_at: Optional[datetime] = DateTimeField(nullable=True, default=None)
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    
    # Campo dinâmico para resposta
    has_starred: Optional[bool] = JSONField(nullable=True, default=False)

    class Meta:
        collection = "stories"
        table = "stories"
