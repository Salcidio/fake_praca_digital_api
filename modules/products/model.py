from enum import Enum
from datetime import datetime
from tabernacleorm import Model, StringField, FloatField, IntegerField, DateTimeField, ForeignKey, JSONField
from typing import Optional, List

class ProductMode(str, Enum):
    IMEDIATA = "imediata"
    LIVE_ONLY = "live_only"
    LOTE = "lote"
    ENCOMENDA = "encomenda"

class ProductStatus(str, Enum):
    AVAILABLE = "available"
    OUT_OF_STOCK = "out_of_stock"
    PAUSED = "paused"
    DELETED = "deleted"

class Product(Model):
    """
    Representa um produto cadastrado em uma bancada.
    """
    bancada_id: str = ForeignKey(to="bancadas", on_delete="CASCADE")
    nome: str = StringField(index=True)
    preco: float = FloatField()
    modo_venda: str = StringField(default=ProductMode.IMEDIATA)
    disponivel_ate: Optional[datetime] = DateTimeField(nullable=True, default=None)
    quantidade_lote: Optional[int] = IntegerField(nullable=True, default=0)
    status: str = StringField(default=ProductStatus.AVAILABLE)
    score: int = IntegerField(default=0)
    member_id: str = ForeignKey(to="bancada_members", on_delete="CASCADE")
    descricao: Optional[str] = StringField(nullable=True, default="")
    media: List[str] = JSONField(default=[])
    categoria_produto_id: Optional[str] = ForeignKey(to="product_categories", on_delete="SET NULL", nullable=True, default=None)

    # Afiliação
    percentagem_afiliacao: float = FloatField(default=0.0)
    # Se preenchido, este produto é uma cópia partilhada; a bancada original é a dona real
    bancada_owner_id: Optional[str] = StringField(nullable=True, default=None)
    # ID do produto original de onde este foi copiado (para rastrear afiliados)
    parent_id: Optional[str] = StringField(nullable=True, default=None)

    # Métricas de Desempenho
    rating_avg: float = FloatField(default=0.0)
    rating_count: int = IntegerField(default=0)
    sales_count: int = IntegerField(default=0)

    # Auditoria
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)
    
    class Meta:
        collection = "products"
        table = "products"

class ProductEvaluation(Model):
    """
    Avaliações de produtos (1 a 5 estrelas) feitas por usuários após a compra.
    """
    product_id: str = ForeignKey(to="products", on_delete="CASCADE")
    user_id: str = ForeignKey(to="users", on_delete="CASCADE")
    stars: int = IntegerField() # 1 a 5
    comment: Optional[str] = StringField(nullable=True, default="")
    
    # Resposta da bancada (opcional)
    reply: Optional[str] = StringField(nullable=True, default=None)
    replied_at: Optional[datetime] = DateTimeField(nullable=True, default=None)

    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)

    class Meta:
        collection = "product_evaluations"
        table = "product_evaluations"
