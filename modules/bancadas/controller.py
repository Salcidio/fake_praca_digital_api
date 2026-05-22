from fastapi import APIRouter, Depends, HTTPException, status, File, UploadFile, BackgroundTasks
from typing import List, Optional
from .schema import (
    BancadaCreate, BancadaResponse, BancadaUpdate, 
    BancadaMemberResponse, CategoryCreate, CategoryResponse,
    BancadaAddressCreate, BancadaAddressResponse, AddMemberByEmailRequest, BancadaInvitationResponse, BancadaMetricsResponse
)
from .service import bancada_service
from api.v1.deps import get_current_user, get_current_user_id
from modules.users.model import User
from modules.users.service import user_service
from core.storage import storage_service
from datetime import datetime

router = APIRouter()

@router.post("/", response_model=BancadaResponse, status_code=status.HTTP_201_CREATED, response_model_exclude_none=True)
async def create_bancada(
    data: BancadaCreate,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Cria uma nova bancada. O usuário autenticado se torna o OWNER.
    """
    # Verifica se o slug já existe
    existing = await bancada_service.get_by_slug(data.slug)
    if existing:
        raise HTTPException(
            status_code=400,
            detail="Uma bancada com este slug já existe."
        )
    
    return await bancada_service.create_bancada(data.dict(), owner_id=current_user_id)

@router.get("/")
async def list_bancadas(
    category: Optional[str] = None,
    skip: int = 0,
    limit: int = 50
):
    """
    Lista todas as bancadas (pode filtrar por categoria).
    Suporta paginação via skip e limit.
    """
    filters = {}
    if category:
        filters["category"] = category
    
    all_items = await bancada_service.list_bancadas(filters)
    
    # Paginação manual (ideal seria no service/database)
    total = len(all_items)
    paginated_items = all_items[skip : skip + limit]
    
    return {
        "items": paginated_items,
        "total": total,
        "skip": skip,
        "limit": limit,
        "has_more": (skip + limit) < total
    }

@router.get("/my-bancadas")
async def get_my_bancadas(current_user_id: str = Depends(get_current_user_id)):
    """
    Retorna todas as bancadas do usuário autenticado com suas respectivas roles.
    """
    return await bancada_service.get_user_bancadas(current_user_id)

@router.get("/verifyBancadaMember/{bancada_id}")
async def verify_bancada_member(
    bancada_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Verifica se o usuário é membro (OWNER ou ADMIN) da bancada.
    """

    role = await bancada_service.get_user_role(bancada_id, current_user_id)
    print("role", role)
    return {"member": role in ["OWNER", "ADMIN"]}

from api.v1.deps import get_current_user, get_current_user_id, get_current_user_id_optional
from urllib.parse import unquote
from .schema import (
    BancadaCreate, BancadaResponse, BancadaUpdate, 
    BancadaMemberResponse, CategoryCreate, CategoryResponse,
    BancadaAddressCreate, BancadaAddressResponse, AddMemberByEmailRequest, 
    BancadaInvitationResponse, BancadaMetricsResponse, BancadaDetailResponse
)
...
@router.get("/{identifier}", response_model=BancadaDetailResponse)
async def get_bancada_detail(
    identifier: str,
    background_tasks: BackgroundTasks,
    current_user_id: Optional[str] = Depends(get_current_user_id_optional)
):
    """
    Busca uma bancada pelo slug (começando com @) ou pelo ID.
    Retorna os detalhes da bancada e a role do usuário se estiver autenticado.
    """
    # Decodifica o identificador caso venha codificado (ex: %40)
    clean_identifier = unquote(identifier)
    
    if clean_identifier.startswith("@"):
        # Busca por slug
        bancada = await bancada_service.get_by_slug(clean_identifier)
        if not bancada:
            raise HTTPException(status_code=404, detail="Bancada não encontrada.")
        
        # Incrementa views — única por utilizador/dia
        await bancada_service.increment_views(str(bancada.id), user_id=current_user_id)
        
        try:
            from integrations.olap.service import OLAPService
            background_tasks.add_task(OLAPService.track_bench_visit, current_user_id or "anonymous", str(bancada.id))
        except Exception as e:
            print(f"[OLAP]  Falha ao agendar evento de visita: {e}")

        # Busca role se autenticado
        role = None
        if current_user_id:
            role = await bancada_service.get_user_role(str(bancada.id), current_user_id)
            
        return {
            "bancada": bancada,
            "role": role
        }
    else:
        # Busca por ID
        bench = await bancada_service.get_bench_by_id(clean_identifier, current_user_id)
        if not bench or not bench.get("bancada"):
            raise HTTPException(status_code=404, detail="Bancada não encontrada.")
        
        try:
            bancada_obj = bench.get("bancada")
            if bancada_obj:
                from integrations.olap.service import OLAPService
                background_tasks.add_task(OLAPService.track_bench_visit, current_user_id or "anonymous", str(bancada_obj.id))
        except Exception as e:
            print(f"[OLAP]  Falha ao agendar evento de visita: {e}")

        return bench

@router.get("/{bancada_id}/metrics", response_model=BancadaMetricsResponse)
async def get_bancada_metrics(
    bancada_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Retorna métricas da bancada. Apenas OWNER ou ADMIN.
    """
    role = await bancada_service.get_user_role(bancada_id, current_user_id)
    # if role not in ["OWNER", "ADMIN"]:
    #     raise HTTPException(status_code=403, detail="Acesso negado.")
    
    return await bancada_service.get_bancada_metrics(bancada_id)

@router.patch("/{bancada_id}", response_model=BancadaResponse, response_model_exclude_none=True)
async def update_bancada(
    bancada_id: str,
    data: BancadaUpdate,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Atualiza dados da bancada. Apenas OWNER ou ADMIN podem realizar esta ação.
    """
    try:
        role = await bancada_service.get_user_role(bancada_id, current_user_id)
        if role not in ["OWNER", "ADMIN"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Você não tem permissão para editar esta bancada."
            )
        print(data.dict(exclude_none=True))
        updated = await bancada_service.update_bancada(bancada_id, data.dict(exclude_unset=True))
        if not updated:
            raise HTTPException(status_code=404, detail="Bancada não encontrada.")
        return updated
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error: {e}")
        raise HTTPException(status_code=500, detail=f"Erro ao actualizar bancada: {str(e)}")

@router.post("/{bancada_id}/members", response_model=BancadaInvitationResponse)
async def invite_member(
    bancada_id: str,
    data: AddMemberByEmailRequest,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Envia um convite para um novo membro por email.
    """
    executor_role = await bancada_service.get_user_role(bancada_id, current_user_id)
    if executor_role not in ["OWNER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Sem permissão.")
    
    user = await user_service.get_by_email(data.usuario_email)
    if not user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    
    if data.role == "OWNER":
        raise HTTPException(status_code=400, detail="Não é possível convidar como OWNER.")

    return await bancada_service.send_invitation(bancada_id, user.id, data.role)

@router.get("/invitations/me", response_model=List[BancadaInvitationResponse])
async def list_my_invitations(current_user_id: str = Depends(get_current_user_id)):
    """
    Lista convites pendentes do usuário logado.
    """
    return await bancada_service.list_user_invitations(current_user_id)

@router.post("/invitations/{invitation_id}/accept")
async def accept_invitation(
    invitation_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Aceita um convite para gerir uma bancada.
    """
    success = await bancada_service.accept_invitation(invitation_id, current_user_id)
    if not success:
        raise HTTPException(status_code=400, detail="Convite inválido ou já processado.")
    return {"status": "success"}

@router.post("/invitations/{invitation_id}/reject")
async def reject_invitation(
    invitation_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Rejeita um convite para gerir uma bancada.
    """
    success = await bancada_service.reject_invitation(invitation_id, current_user_id)
    if not success:
        raise HTTPException(status_code=400, detail="Convite inválido ou já processado.")
    return {"status": "success"}

@router.get("/{bancada_id}/members", response_model=List[BancadaMemberResponse])
async def list_members(bancada_id: str):
    """
    Lista todos os membros de uma bancada.
    """
    return await bancada_service.list_members(bancada_id)

# --- Categorias (Geralmente administrativas) ---

@router.post("/categories", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(data: CategoryCreate):
    """
    Cadastra uma nova categoria (Administrativo).
    """
    return await bancada_service.create_category(data.dict())

@router.get("/categories/all", response_model=List[CategoryResponse])
async def list_categories():
    """
    Lista todas as categorias ativas.
    """
    return await bancada_service.list_categories()

# --- Endereços da Bancada ---

@router.post("/{bancada_id}/addresses", response_model=BancadaAddressResponse)
async def add_address(
    bancada_id: str,
    data: BancadaAddressCreate,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Adiciona um endereço à bancada. Apenas OWNER ou ADMIN podem realizar esta ação.
    """
    role = await bancada_service.get_user_role(bancada_id, current_user_id)
    if role not in ["OWNER", "ADMIN"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sem permissão para adicionar endereços."
        )
    
    return await bancada_service.add_address(bancada_id, data.dict())

@router.get("/{bancada_id}/addresses", response_model=List[BancadaAddressResponse])
async def list_addresses(bancada_id: str):
    """
    Lista os endereços de uma bancada.
    """
    return await bancada_service.list_addresses(bancada_id)

from core.image_utils import process_image

# --- Upload de Imagens ---

@router.post("/{bancada_id}/logo", response_model=BancadaResponse, response_model_exclude_none=True)
async def upload_logo(
    bancada_id: str,
    file: UploadFile = File(...),
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Upload de logo para a bancada (Max 10MB, Otimizado).
    """
    role = await bancada_service.get_user_role(bancada_id, current_user_id)
    if role not in ["OWNER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Sem permissão.")

    try:
        content = await file.read()
        optimized_content = process_image(content)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    filename = f"bancada_{bancada_id}_logo_{int(datetime.now().timestamp())}.jpg"
    url = await storage_service.upload_file(optimized_content, filename, "image/jpeg")

    if not url:
        raise HTTPException(status_code=500, detail="Erro ao fazer upload da imagem.")

    return await bancada_service.update_bancada(bancada_id, {"logo": url})


@router.post("/{bancada_id}/cover", response_model=BancadaResponse, response_model_exclude_none=True)
async def upload_cover(
    bancada_id: str,
    file: UploadFile = File(...),
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Upload de capa para a bancada (Max 10MB, Otimizado).
    """
    role = await bancada_service.get_user_role(bancada_id, current_user_id)
    if role not in ["OWNER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Sem permissão.")

    try:
        content = await file.read()
        optimized_content = process_image(content)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    filename = f"bancada_{bancada_id}_cover_{int(datetime.now().timestamp())}.jpg"
    url = await storage_service.upload_file(optimized_content, filename, "image/jpeg")

    if not url:
        raise HTTPException(status_code=500, detail="Erro ao fazer upload da imagem.")

    return await bancada_service.update_bancada(bancada_id, {"cover": url})


# --- Área Administrativa (Managers) ---

@router.get("/admin/unverified", response_model=List[BancadaResponse])
async def list_unverified_bancadas():
    """
    Lista todas as bancadas aguardando verificação (Acesso livre temporário).
    """
    from .model import Bancada
    return await Bancada.find({"is_verified": False}).all()

@router.patch("/{bancada_id}/verify", response_model=BancadaResponse)
async def verify_bancada(
    bancada_id: str,
    is_verified: bool = True
):
    """
    Aprova (verifica) ou desativa a verificação de uma bancada (Acesso livre temporário).
    """
    bancada = await bancada_service.update_bancada(bancada_id, {"is_verified": is_verified})
    if not bancada:
        raise HTTPException(status_code=404, detail="Bancada não encontrada.")
    return bancada

# --- Follow / Unfollow ---

@router.post("/{bancada_id}/follow")
async def follow_bancada(
    bancada_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Segue uma bancada.
    """
    success = await bancada_service.follow_bancada(bancada_id, current_user_id)
    if not success:
        return {"status": "already_following", "message": "Você já segue esta bancada."}
    return {"status": "success", "message": "Agora você segue esta bancada."}

@router.delete("/{bancada_id}/unfollow")
async def unfollow_bancada(
    bancada_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Deixa de seguir uma bancada.
    """
    success = await bancada_service.unfollow_bancada(bancada_id, current_user_id)
    if not success:
        raise HTTPException(status_code=400, detail="Você não segue esta bancada.")
    return {"status": "success", "message": "Você deixou de seguir esta bancada."}

@router.get("/{bancada_id}/followers")
async def get_followers(bancada_id: str):
    """
    Lista os seguidores de uma bancada.
    """
    return await bancada_service.get_followers(bancada_id)

@router.get("/following/me")
async def get_my_following(current_user_id: str = Depends(get_current_user_id)):
    """
    Lista as bancadas que o usuário autenticado segue.
    """
    return await bancada_service.get_following(current_user_id)

@router.get("/{bancada_id}/is-following")
async def is_following_bancada(
    bancada_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Verifica se o usuário autenticado segue a bancada.
    Retorna { "is_following": bool }
    """
    result = await bancada_service.is_following(bancada_id, current_user_id)
    return {"is_following": result}

from .schema import BancadaDeliveryPersonResponse, AddDeliveryPersonRequest

# --- Gestão de Entregadores da Bancada ---

@router.get("/{bancada_id}/delivery-people", response_model=List[BancadaDeliveryPersonResponse])
async def list_delivery_people(
    bancada_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Lista todos os entregadores ativos de uma bancada. Apenas OWNER ou ADMIN.
    """
    role = await bancada_service.get_user_role(bancada_id, current_user_id)
    if role not in ["OWNER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Sem permissão para listar entregadores.")
    
    return await bancada_service.list_delivery_people(bancada_id)

@router.post("/{bancada_id}/delivery-people", response_model=BancadaDeliveryPersonResponse)
async def add_delivery_person(
    bancada_id: str,
    data: AddDeliveryPersonRequest,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Vincula um utilizador como entregador da bancada. Apenas OWNER ou ADMIN.
    """
    role = await bancada_service.get_user_role(bancada_id, current_user_id)
    if role not in ["OWNER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Sem permissão para gerir entregadores.")
    
    # Busca usuário por email ou ID
    user = await user_service.get_by_email(data.user_identifier)
    if not user:
        user = await user_service.get_by_id(data.user_identifier)
        
    if not user:
        raise HTTPException(status_code=404, detail="Utilizador não encontrado.")
        
    dp = await bancada_service.add_delivery_person(bancada_id, user.id)
    return {"id": dp.id, "user": user, "created_at": dp.created_at}

@router.delete("/{bancada_id}/delivery-people/{user_id}")
async def remove_delivery_person(
    bancada_id: str,
    user_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Remove o vínculo de um entregador com a bancada. Apenas OWNER ou ADMIN.
    """
    role = await bancada_service.get_user_role(bancada_id, current_user_id)
    if role not in ["OWNER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Sem permissão para gerir entregadores.")
        
    success = await bancada_service.remove_delivery_person(bancada_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Entregador não encontrado.")
    return {"status": "success"}

@router.get("/{bancada_id}/deliveries")
async def list_bancada_deliveries(
    bancada_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Lista todas as entregas (pendentes, em trânsito, concluídas) vinculadas a esta bancada.
    """
    role = await bancada_service.get_user_role(bancada_id, current_user_id)
    if role not in ["OWNER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Acesso negado.")
    
    from modules.orders.model import Delivery
    return await Delivery.find({"bancada_id": bancada_id}).populate("order_id").all()



