from fastapi import APIRouter, HTTPException, Depends
from typing import List
from .address_service import address_service
from .schema import UserAddressCreate, UserAddressResponse
from api.v1.deps import get_current_user_id

router = APIRouter()


@router.get("/", response_model=List[UserAddressResponse], summary="Listar os meus endereços")
async def list_my_addresses(current_user_id: str = Depends(get_current_user_id)):
    """Retorna todos os endereços de entrega do utilizador autenticado."""
    return await address_service.list_addresses(current_user_id)


@router.post("/", response_model=UserAddressResponse, status_code=201, summary="Adicionar endereço")
async def create_address(
    data: UserAddressCreate,
    current_user_id: str = Depends(get_current_user_id),
):
    """Cria um novo endereço de entrega para o utilizador. Se `is_default=True`, desmarca os outros."""
    return await address_service.create_address(current_user_id, data.dict())


@router.get("/{address_id}", response_model=UserAddressResponse, summary="Obter endereço")
async def get_address(address_id: str, current_user_id: str = Depends(get_current_user_id)):
    """Retorna um endereço específico do utilizador autenticado."""
    address = await address_service.get_address(address_id, current_user_id)
    if not address:
        raise HTTPException(status_code=404, detail="Endereço não encontrado.")
    return address


@router.patch("/{address_id}", response_model=UserAddressResponse, summary="Atualizar endereço")
async def update_address(
    address_id: str,
    data: UserAddressCreate,
    current_user_id: str = Depends(get_current_user_id),
):
    """Atualiza os dados de um endereço. Se `is_default=True`, desmarca os outros."""
    address = await address_service.update_address(address_id, current_user_id, data.dict(exclude_none=True))
    if not address:
        raise HTTPException(status_code=404, detail="Endereço não encontrado.")
    return address


@router.delete("/{address_id}", status_code=204, summary="Remover endereço")
async def delete_address(address_id: str, current_user_id: str = Depends(get_current_user_id)):
    """Remove permanentemente um endereço do utilizador."""
    success = await address_service.delete_address(address_id, current_user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Endereço não encontrado.")
