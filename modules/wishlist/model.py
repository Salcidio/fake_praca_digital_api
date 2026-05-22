from datetime import datetime
from tabernacleorm import Model, ForeignKey, DateTimeField, StringField
from typing import Optional

class WishlistItem(Model):
    """
    Representa um produto guardado pelo utilizador para ver depois.
    """
    user_id: str = ForeignKey(to="users", on_delete="CASCADE")
    product_id: str = ForeignKey(to="products", on_delete="CASCADE")
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)

    class Meta:
        collection = "wishlist"
        table = "wishlist"
