from typing import List, Optional
from .model import ProductCategory

class ProductCategoryService:
    @staticmethod
    async def create_category(data: dict) -> ProductCategory:
        category = ProductCategory(**data)
        await category.save()
        return category

    @staticmethod
    async def get_by_id(category_id: str) -> Optional[ProductCategory]:
        return await ProductCategory.find({"id": category_id}).first()

    @staticmethod
    async def list_categories(only_active: bool = True) -> List[ProductCategory]:
        filters = {}
        if only_active:
            filters["is_active"] = True
        return await ProductCategory.find(filters)

    @staticmethod
    async def update_category(category_id: str, data: dict) -> Optional[ProductCategory]:
        category = await ProductCategory.find({"id": category_id}).first()
        if not category:
            return None
        
        for key, value in data.items():
            if value is not None:
                setattr(category, key, value)
        
        await category.save()
        return category

    @staticmethod
    async def delete_category(category_id: str) -> bool:
        category = await ProductCategory.find({"id": category_id}).first()
        if not category:
            return False
        await category.delete()
        return True

product_category_service = ProductCategoryService()
