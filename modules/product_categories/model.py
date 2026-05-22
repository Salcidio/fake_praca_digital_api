from tabernacleorm import Model, StringField, BooleanField, DateTimeField
from datetime import datetime
from typing import Optional

class ProductCategory(Model):
    """
    Categorias de produtos, cadastradas por administradores.
    """
    name: str = StringField(unique=True, index=True)
    icon: Optional[str] = StringField(nullable=True, default=None)
    description: Optional[str] = StringField(nullable=True, default="")
    is_active: bool = BooleanField(default=True)
    
    created_at: Optional[datetime] = DateTimeField(auto_now_add=True, default=None)
    updated_at: Optional[datetime] = DateTimeField(auto_now=True, default=None)

    class Meta:
        collection = "product_categories"
        table = "product_categories"
