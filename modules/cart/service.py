from .model import Cart
from modules.products.service import product_service
from typing import Optional

class CartService:
    async def get_or_create_cart(self, user_id: str) -> Cart:
        cart = await Cart.find({"user_id": user_id}).first()
        if not cart:
            cart = Cart(user_id=user_id, items=[], total=0.0)
            await cart.save()
        return cart

    async def sync_cart(self, user_id: str, items: list, total: float) -> Cart:
        cart = await self.get_or_create_cart(user_id)
        cart.items = items
        cart.total = total
        await cart.save()
        return cart

    async def add_item(self, user_id: str, product_id: str, quantity: int) -> Cart:
        cart = await self.get_or_create_cart(user_id)
        
        product = await product_service.get_by_id(product_id)
        if not product:
            return cart

        # Update or add item
        items = list(cart.items)
        found = False
        for item in items:
            if item["produtoId"] == product_id:
                item["quantidade"] += quantity
                found = True
                break
        
        if not found:
            items.append({"produtoId": product_id, "quantidade": quantity})
        
        cart.items = items
        
        # Recalculate total
        new_total = 0.0
        for item in items:
            p = await product_service.get_by_id(item["produtoId"])
            if p:
                new_total += p.preco * item["quantidade"]
        
        cart.total = new_total
        await cart.save()
        return cart

    async def remove_item(self, user_id: str, product_id: str) -> Cart:
        cart = await self.get_or_create_cart(user_id)
        
        items = [item for item in cart.items if item["produtoId"] != product_id]
        cart.items = items
        
        # Recalculate total
        new_total = 0.0
        for item in items:
            p = await product_service.get_by_id(item["produtoId"])
            if p:
                new_total += p.preco * item["quantidade"]
        
        cart.total = new_total
        await cart.save()
        return cart

    async def clear_cart(self, user_id: str):
        cart = await self.get_or_create_cart(user_id)
        cart.items = []
        cart.total = 0.0
        await cart.save()

    async def get_full_cart(self, user_id: str):
        cart = await self.get_or_create_cart(user_id)
        # Populate items with product data
        full_items = []
        for item in cart.items:
            product = await product_service.get_by_id(item["produtoId"])
            if product:
                full_items.append({
                    "product": product,
                    "quantidade": item["quantidade"]
                })
        
        return {
            "user_id": cart.user_id,
            "items": full_items,
            "total": cart.total,
            "updated_at": cart.updated_at
        }

cart_service = CartService()
