from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
from .service import user_service
from .schema import UserCreate, UserResponse
from .model import User
from api.v1.deps import get_current_user, get_current_user_id

router = APIRouter()

from core.security import get_password_hash

@router.post("/", response_model=UserResponse)
async def create_user(user_req: UserCreate):
    user_data = user_req.dict()
    password = user_data.pop("password")
    user_data["password_hash"] = get_password_hash(password)
    return await user_service.create_user(user_data)

@router.get("/", response_model=List[UserResponse])
async def list_users():
    return await user_service.list_users()

# Mobile-side modification ------> 
@router.get("/searchUser", response_model=UserResponse)
async def search_user(
    email: Optional[str] = None,
    phone: Optional[str] = None,
    username: Optional[str] = None,
):
    user = await user_service.find_user(email=email, phone=phone, username=username)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user
# Mobile-side modification ------> 

@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: str):
    user = await user_service.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

from .prefs_schema import UserPreferencesCreate, UserPreferencesResponse

@router.post("/me/preferences", response_model=UserPreferencesResponse)
async def set_user_preference(
    pref_req: UserPreferencesCreate,
    user_id: str = Depends(get_current_user_id)
):
    return await user_service.set_preference(
        user_id=user_id,
        categoria_id=pref_req.categoria_id,
        peso=pref_req.peso
    )

@router.get("/me/preferences", response_model=List[UserPreferencesResponse])
async def list_user_preferences(
    user_id: str = Depends(get_current_user_id)
):
    return await user_service.get_preferences(user_id=user_id)

# --- Endereços ---

from .schema import UserAddressCreate, UserAddressResponse
from .model import UserAddress

@router.post("/me/addresses", response_model=UserAddressResponse)
async def create_address(
    address_req: UserAddressCreate,
    user_id: str = Depends(get_current_user_id)
):
    """Cria um novo endereço de entrega com suporte a coordenadas GPS."""
    address = UserAddress(user_id=user_id, **address_req.dict())
    await address.save()
    return address

@router.get("/me/addresses", response_model=List[UserAddressResponse])
async def list_addresses(current_user_id: str = Depends(get_current_user_id)):
    """Lista todos os endereços do usuário atual."""
    return await user_service.list_addresses(current_user_id)

@router.get("/search/delivery-people", response_model=List[UserResponse])
async def search_delivery_people(
    query: Optional[str] = None,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Busca utilizadores que se marcaram como entregadores (is_delivery_person=True).
    Pode filtrar por nome ou email.
    """
    filters = {"is_delivery_person": True}
    if query:
        filters["$or"] = [
            {"name": {"$regex": query, "$options": "i"}},
            {"email": {"$regex": query, "$options": "i"}}
        ]
    
    return await User.find(filters).all()

@router.get("/me/addresses/{address_id}", response_model=UserAddressResponse)
async def get_address(address_id: str, user_id: str = Depends(get_current_user_id)):
    """Busca um endereço específico do utilizador."""
    address = await UserAddress.find({"id": address_id, "user_id": user_id}).first()
    if not address:
        raise HTTPException(status_code=404, detail="Endereço não encontrado.")
    return address
