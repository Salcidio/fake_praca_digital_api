from .model import UserAddress
from typing import List, Optional
from datetime import datetime

class UserAddressService:
    async def create_address(self, user_id: str, data: dict) -> UserAddress:
        # Se for o primeiro endereço ou marcado como padrão, desmarca outros
        if data.get("is_default"):
            await self._unset_others_default(user_id)
        
        address = UserAddress(user_id=user_id, **data)
        await address.save()
        return address

    async def list_addresses(self, user_id: str) -> List[UserAddress]:
        # Popula o user_id para mostrar o nome completo conforme pedido
        return await UserAddress.find({"user_id": user_id}).populate("user_id").all()

    async def get_address(self, address_id: str, user_id: str) -> Optional[UserAddress]:
        return await UserAddress.find({"id": address_id, "user_id": user_id}).populate("user_id").first()

    async def update_address(self, address_id: str, user_id: str, data: dict) -> Optional[UserAddress]:
        address = await UserAddress.find({"id": address_id, "user_id": user_id}).first()
        if not address:
            return None
        
        if data.get("is_default"):
            await self._unset_others_default(user_id)

        for key, value in data.items():
            setattr(address, key, value)
        
        address.updated_at = datetime.utcnow()
        await address.save()
        return address

    async def delete_address(self, address_id: str, user_id: str) -> bool:
        address = await UserAddress.find({"id": address_id, "user_id": user_id}).first()
        if address:
            await address.delete()
            return True
        return False

    async def _unset_others_default(self, user_id: str):
        # Desmarca todos os endereços do usuário como padrão
        others = await UserAddress.find({"user_id": user_id, "is_default": True}).all()
        for addr in others:
            addr.is_default = False
            await addr.save()

address_service = UserAddressService()
