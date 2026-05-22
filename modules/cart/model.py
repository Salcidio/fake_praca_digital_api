from datetime import datetime
from tabernacleorm import Model, ForeignKey, DateTimeField, JSONField, FloatField
from typing import Optional, List

class Cart(Model):
    """
    Carrinho de compras sincronizado do utilizador.
    """
    user_id: str = ForeignKey(to="users", on_delete="CASCADE", unique=True)
    items: List[dict] = JSONField(default=[]) # [{produtoId, quantidade}]
    total: float = FloatField(default=0.0)
    
    updated_at: datetime = DateTimeField(auto_now=True, default=None)

    class Meta:
        collection = "carts"
        table = "carts"
