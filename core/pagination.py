from typing import TypeVar, Generic, List
from pydantic import BaseModel

T = TypeVar('T')

class PaginatedResponse(BaseModel, Generic[T]):
    """Response paginada genérica"""
    items: List[T]
    total: int
    skip: int
    limit: int
    has_more: bool
    
    class Config:
        from_attributes = True

def paginate(items: List[T], skip: int = 0, limit: int = 50) -> dict:
    """
    Utility function para paginar listas.
    
    Args:
        items: Lista completa de items
        skip: Número de items a pular
        limit: Número máximo de items a retornar
        
    Returns:
        Dict com items paginados e metadados
    """
    total = len(items)
    paginated_items = items[skip : skip + limit]
    
    return {
        "items": paginated_items,
        "total": total,
        "skip": skip,
        "limit": limit,
        "has_more": (skip + limit) < total
    }
