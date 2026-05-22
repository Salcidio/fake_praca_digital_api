from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List, Union, Any
from .model import ProductMode, ProductStatus

class ProductBase(BaseModel):
    nome: str
    preco: float
    modo_venda: ProductMode = ProductMode.IMEDIATA
    disponivel_ate: Optional[datetime] = None
    quantidade_lote: Optional[int] = 0
    status: ProductStatus = ProductStatus.AVAILABLE
    descricao: Optional[str] = ""
    media: List[str] = []
    percentagem_afiliacao: float = 0.0
    categoria_produto_id: Optional[str] = None

class ProductCreate(ProductBase):
    bancada_id: str
    member_id: str

class ProductUpdate(BaseModel):
    nome: Optional[str] = None
    preco: Optional[float] = None
    modo_venda: Optional[ProductMode] = None
    disponivel_ate: Optional[datetime] = None
    quantidade_lote: Optional[int] = None
    status: Optional[ProductStatus] = None
    percentagem_afiliacao: Optional[float] = None
    descricao: Optional[str] = None
    media: Optional[List[str]] = None
    categoria_produto_id: Optional[str] = None

class ProductResponse(ProductBase):
    id: str
    bancada_id: Union[str, Any]
    member_id: Union[str, Any]
    bancada_owner_id: Optional[str] = None
    parent_id: Optional[str] = None
    rating_avg: float = 0.0
    rating_count: int = 0
    sales_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class ProductEvaluationCreate(BaseModel):
    stars: int # 1-5
    comment: Optional[str] = None

class ProductEvaluationResponse(BaseModel):
    id: str
    product_id: str
    user_id: Any # Objeto User populado
    stars: int
    comment: Optional[str] = None
    reply: Optional[str] = None
    replied_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True

class AffiliateMetricsResponse(BaseModel):
    total_sales: int
    total_commission: float
    total_views: int

class PaginationMeta(BaseModel):
    total: int
    page: int
    size: int
    has_more: bool

class PaginatedProductResponse(BaseModel):
    items: List[ProductResponse]
    pagination: PaginationMeta

class ShareProductRequest(BaseModel):
    """Payload para repartilhar um produto a outra bancada (afiliação)."""
    bancada_id: str
    produto_id: str
