from datetime import datetime
from typing import Optional
# pyrefly: ignore [missing-import]
from tabernacleorm import Model, StringField, BooleanField, DateTimeField, JSONField, TextField, ForeignKey


class Ad(Model):
    """
    Represents a promotional Ad linked to a Bancada.
    Supports a background image (uploaded separately) and optional discount info.
    """
    title: str = StringField(index=True)
    description: str = TextField(default="")

    # Uploaded separately via /{ad_id}/background-image endpoint
    background_image: Optional[str] = StringField(nullable=True, default=None)

    # Linked bancada
    bancada_id: str = ForeignKey(to="bancadas", on_delete="CASCADE")

    # Discount info: { "enable": bool, "type": "percentage"|"fixed", "value": float, "label": str }
    discount: dict = JSONField(default={
        "enable": False,
        "type": "percentage",
        "value": 0,
        "label": ""
    })

    is_active: bool = BooleanField(default=True)
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)

    class Meta:
        collection = "ads"
        table = "ads"
