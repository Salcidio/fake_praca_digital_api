from fastapi import APIRouter, HTTPException, status, Query
from typing import List
from .schema import ProductCategoryCreate, ProductCategoryUpdate, ProductCategoryResponse
from .service import product_category_service

router = APIRouter()

@router.post("/", response_model=ProductCategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(data: ProductCategoryCreate):
    """
    Cadastra uma nova categoria de produto (Uso Administrativo).
    """
    return await product_category_service.create_category(data.dict())

@router.get("/", response_model=List[ProductCategoryResponse])
async def list_categories(all: bool = Query(False, description="Se True, lista inclusive inativas")):
    """
    Lista todas as categorias de produtos disponíveis.
    """
    return await product_category_service.list_categories(only_active=not all)

@router.get("/{category_id}", response_model=ProductCategoryResponse)
async def get_category(category_id: str):
    """
    Busca uma categoria de produto pelo ID.
    """
    category = await product_category_service.get_by_id(category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Categoria não encontrada.")
    return category

@router.patch("/{category_id}", response_model=ProductCategoryResponse)
async def update_category(category_id: str, data: ProductCategoryUpdate):
    """
    Atualiza dados de uma categoria de produto.
    """
    updated = await product_category_service.update_category(category_id, data.dict(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Categoria não encontrada.")
    return updated
