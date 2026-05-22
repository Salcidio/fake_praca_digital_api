from typing import Optional, List
from .model import Ad


class AdService:
    """CRUD service for the Ads module."""

    async def create_ad(self, data: dict) -> Ad:
        ad = Ad(**data)
        await ad.save()
        return ad

    async def get_by_id(self, ad_id: str) -> Optional[Ad]:
        return await Ad.find_one({"id": ad_id})

    async def list_ads(
        self,
        filters: dict,
        skip: int = 0,
        limit: int = 50,
    ) -> List[Ad]:
        all_ads = await Ad.find(filters).all()
        return all_ads[skip: skip + limit], len(all_ads)

    async def update_ad(self, ad_id: str, data: dict) -> Optional[Ad]:
        ad = await self.get_by_id(ad_id)
        if not ad:
            return None
        for key, value in data.items():
            setattr(ad, key, value)
        await ad.save()
        return ad

    async def delete_ad(self, ad_id: str) -> bool:
        ad = await self.get_by_id(ad_id)
        if not ad:
            return False
        await ad.delete()
        return True

    async def list_by_bancada(
        self,
        bancada_id: str,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple:
        return await self.list_ads({"bancada_id": bancada_id}, skip, limit)


ad_service = AdService()
