from fastapi import APIRouter, Depends
from api.v1.deps import get_current_user_id
from .service import cart_service
from .schema import CartUpdate, CartResponse, AddToCartInput
from typing import List

router = APIRouter()

@router.get("/", response_model=CartResponse)
async def get_cart(current_user_id: str = Depends(get_current_user_id)):
    return await cart_service.get_full_cart(current_user_id)

@router.post("/add", response_model=CartResponse)
async def add_to_cart(
    data: AddToCartInput,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Adiciona um produto ao carrinho ou aumenta a quantidade se já existir.
    """
    await cart_service.add_item(current_user_id, data.produtoId, data.quantidade)
    return await cart_service.get_full_cart(current_user_id)

@router.delete("/item/{product_id}", response_model=CartResponse)
async def remove_from_cart(
    product_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Remove um produto completamente do carrinho.
    """
    await cart_service.remove_item(current_user_id, product_id)
    return await cart_service.get_full_cart(current_user_id)

@router.post("/sync", response_model=CartResponse)
async def sync_cart(
    data: CartUpdate,
    current_user_id: str = Depends(get_current_user_id)
):
    await cart_service.sync_cart(current_user_id, [item.dict() for item in data.items], data.total)
    return await cart_service.get_full_cart(current_user_id)
