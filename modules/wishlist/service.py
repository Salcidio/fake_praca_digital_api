from .model import WishlistItem
from modules.products.service import product_service
from typing import List
from fastapi import HTTPException

class WishlistService:
    async def add_to_wishlist(self, user_id: str, product_id: str) -> WishlistItem:
        # Check if already exists
        existing = await WishlistItem.find({"user_id": user_id, "product_id": product_id}).first()
        if existing:
            raise HTTPException(
                status_code=400, 
                detail="Este produto já foi adicionado à sua lista de desejos"
            )
        
        item = WishlistItem(user_id=user_id, product_id=product_id)
        await item.save()
        return item

    async def remove_from_wishlist(self, user_id: str, product_id: str) -> bool:
        item = await WishlistItem.find({"user_id": user_id, "product_id": product_id}).first()
        if item:
            await item.delete()
            return True
        return False

    async def get_user_wishlist(self, user_id: str) -> List[WishlistItem]:
        # Usando .populate() do tabernacleorm para trazer os dados do produto
        items = await WishlistItem.find({"user_id": user_id}).populate("product_id").all()
        
        # Garantir que a bancada do produto também esteja populada
        for item in items:
            if hasattr(item.product_id, "id"):
                 # Se o tabernacle não populou recursivamente, fazemos manual para garantir a bancada
                 await product_service._populate_bancadas([item.product_id])
                 
        return items

wishlist_service = WishlistService()
