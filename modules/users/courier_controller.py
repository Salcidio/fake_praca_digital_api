from modules.users.service import UserService
from core.image_utils import process_image
from fastapi import APIRouter, Depends, HTTPException, File, UploadFile
from api.v1.deps import get_current_user_id
from .model import CourierProfile
from modules.bancadas.model import BancadaDeliveryPerson, Bancada
from .courier_schema import CourierProfileCreate, CourierProfileUpdate, CourierProfileResponse, BancadaCourierInvitationResponse
from typing import List, Optional
from core.storage import storage_service
from datetime import datetime

router = APIRouter()

@router.post("/profile", response_model=CourierProfileResponse, summary="Criar ou Atualizar Perfil", description="Permite ao usuário criar ou atualizar o seu perfil profissional de entregador.")
async def create_or_update_profile(
    profile_req: CourierProfileCreate,
    user_id: str = Depends(get_current_user_id)
):
    """Cria ou atualiza o perfil profissional do entregador."""
    profile = await CourierProfile.find({"user_id": user_id}).first()
    if profile:
        profile.license_number = profile_req.license_number
        profile.vehicle_type = profile_req.vehicle_type
        profile.vehicle_model = profile_req.vehicle_model
        # Merge de documentos se já existirem
        if profile_req.documents:
            new_docs = profile.documents or {}
            new_docs.update(profile_req.documents)
            profile.documents = new_docs
        await profile.save()
    else:
        profile = CourierProfile(user_id=user_id, **profile_req.dict())
        await profile.save()

    return profile

@router.get("/profile", response_model=CourierProfileResponse, summary="Ver Meu Perfil", description="Retorna os dados profissionais e status do entregador logado.")
async def get_my_profile(user_id: str = Depends(get_current_user_id)):
    """Retorna o perfil do entregador logado."""
    profile = await CourierProfile.find({"user_id": user_id}).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Perfil de entregador não encontrado.")
    return profile

@router.get("/invitations", response_model=List[BancadaCourierInvitationResponse], summary="Listar Convites", description="Lista todos os convites de bancadas recebidos para trabalhar como entregador.")
async def list_my_invitations(user_id: str = Depends(get_current_user_id)):
    """Lista convites de bancadas para ser entregador."""
    invitations = await BancadaDeliveryPerson.find({"user_id": user_id}).all()
    
    # Adicionar detalhes da bancada para facilitar no frontend
    for invite in invitations:
        bancada = await Bancada.find({"id": str(invite.bancada_id)}).first()
        if bancada:
            invite.bancada_name = bancada.name
            
    return invitations

@router.post("/invitations/{invitation_id}/accept", summary="Aceitar Convite", description="Aceita um convite de afiliação de uma bancada específica.")
async def accept_invitation(
    invitation_id: str,
    user_id: str = Depends(get_current_user_id)
):
    """Aceita um convite de uma bancada."""
    invite = await BancadaDeliveryPerson.find({"id": invitation_id, "user_id": user_id}).first()
    if not invite:
        raise HTTPException(status_code=404, detail="Convite não encontrado.")
    
    invite.status = "ACCEPTED"
    await invite.save()
    
    return {"status": "success", "message": "Agora você é um entregador oficial desta bancada."}

@router.patch("/status", summary="Atualizar Status Online", description="Define se o entregador está disponível ou não para receber novas solicitações em tempo real.")
async def update_online_status(
    data: dict, # {"is_online": bool}
    user_id: str = Depends(get_current_user_id)
):
    """Atualiza se o entregador está disponível para novas entregas."""
    profile = await CourierProfile.find({"user_id": user_id}).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Perfil não encontrado.")
    
    profile.is_online = data.get("is_online", False)
    await profile.save()
    return {"status": "success", "is_online": profile.is_online}


# MOBILE_EXTENDED
# Endpoint to update courier localization
@router.post('/{courier_profile_id}/localization/update',summary="Update delivery information ", description="this will be used to optimaze the delivery retrival algorithm")
async def update_courier_localization(courier_profile_id:str,latitude:float,longitude:float):
    #update courier localization
    profile = await CourierProfile.find({"id":courier_profile_id}).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Perfil de entregador não encontrado.")
    profile.latitude = latitude
    profile.longitude = longitude
    await profile.save()
    return profile



@router.get(
    "/nearestCourier",
    summary="Couriers próximos",
    description=(
        "Dado um ponto geográfico (lat/lng), retorna os entregadores online "
        "mais próximos ordenados por distância crescente."
    ),
)
async def nearest_couriers(
    lat: float,
    lng: float,
    limit: int = 10,
    bancada_id: Optional[str] = None,
):
    """
    Parâmetros:
    - **lat** / **lng**: coordenadas do solicitante.
    - **limit**: máximo de entregadores a retornar (default 10).
    - **bancada_id**: filtra apenas entregadores vinculados a esta bancada.
    """
    # 1. Busca apenas entregadores online com localização registada
    filters: dict = {"is_online": True}
    all_couriers = await CourierProfile.find(filters).all()

    # 2. Se filtro por bancada: restringe aos user_ids vinculados
    if bancada_id:
        linked = await BancadaDeliveryPerson.find(
            {"bancada_id": bancada_id, "is_active": True, "status": "ACCEPTED"}
        ).all()
        linked_ids = {str(dp.user_id) for dp in linked}
        all_couriers = [c for c in all_couriers if str(c.user_id) in linked_ids]

    # 3. Calcula distância — ignora entregadores sem coordenadas
    results = []
    for courier in all_couriers:
        try:
            c_lat = float(courier.latitude)
            c_lng = float(courier.longitude)
        except (TypeError, ValueError):
            # Sem coordenadas válidas → ignorar
            continue

        distance_km = UserService.haversine_km(lat, lng, c_lat, c_lng)
        entry = {
            "id": str(courier.id),
            "user_id": str(courier.user_id),
            "vehicle_type": courier.vehicle_type,
            "vehicle_model": courier.vehicle_model,
            "status": courier.status,
            "latitude": c_lat,
            "longitude": c_lng,
            "last_location_update": courier.lastLocationUpdate,
            "distance_km": round(distance_km, 3),
        }
        results.append(entry)

    if not results:
        raise HTTPException(status_code=404, detail="Nenhum entregador disponível encontrado nas proximidades.")

    # 4. Ordena por distância e aplica limite
    results.sort(key=lambda x: x["distance_km"])
    results = results[:limit]

    return {
        "total": len(results),
        "origin": {"lat": lat, "lng": lng},
        "couriers": results,
    }

# Endpoint to upload  vehicle photos
@router.post("/{courier_profile_id}/vehicle/photos", response_model=CourierProfileResponse,summary="Upload of vehicle photos", description="Endpoint to upload  vehicle photos")
async def upload_vehicle_pictures(
    courier_profile_id: str,
    front: UploadFile = File(...),
    back: UploadFile = File(...),
):
    """
    Upload de fotos do veículo do courier (frente e verso).
    """
    try:
        # Ler e otimizar as duas imagens
        front_content = await front.read()
        back_content = await back.read()
        
        optimized_front = process_image(front_content)
        optimized_back = process_image(back_content)
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    timestamp = int(datetime.now().timestamp())
    
    # Gerar nomes únicos
    front_filename = f"courier_{courier_profile_id}_vehicle_front_{timestamp}.jpg"
    back_filename = f"courier_{courier_profile_id}_vehicle_back_{timestamp}.jpg"

    # Fazer upload
    front_url = await storage_service.upload_file(optimized_front, front_filename, "image/jpeg")
    back_url = await storage_service.upload_file(optimized_back, back_filename, "image/jpeg")

    if not front_url or not back_url:
        raise HTTPException(status_code=500, detail="Erro ao fazer upload das imagens.")

    # Atualizar o courier com as duas URLs
    update_data = {
        "documents": {
            "vehicle_front": front_url,
            "vehicle_back": back_url
        }
    }

    # Atualiza o perfil do entregador
    profile = await CourierProfile.find({"id": courier_profile_id}).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Perfil de entregador não encontrado.")
    profile.documents = update_data["documents"]
    await profile.save()
    
    return profile