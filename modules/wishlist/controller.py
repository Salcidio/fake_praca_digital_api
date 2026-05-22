from fastapi import APIRouter, Depends, HTTPException
from typing import List
from api.v1.deps import get_current_user_id
from .service import wishlist_service
from .schema import WishlistCreate, WishlistResponse

router = APIRouter()

@router.post("/", response_model=WishlistResponse)
async def add_to_wishlist(
    data: WishlistCreate,
    current_user_id: str = Depends(get_current_user_id)
):
    return await wishlist_service.add_to_wishlist(current_user_id, data.product_id)

@router.get("/", response_model=List[WishlistResponse])
async def get_wishlist(current_user_id: str = Depends(get_current_user_id)):
    return await wishlist_service.get_user_wishlist(current_user_id)

@router.delete("/{product_id}")
async def remove_from_wishlist(
    product_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    success = await wishlist_service.remove_from_wishlist(current_user_id, product_id)
    if not success:
        raise HTTPException(status_code=404, detail="Item not found in wishlist")
    return {"status": "success"}
