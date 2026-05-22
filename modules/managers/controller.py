from fastapi import APIRouter, Depends, Request, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from typing import List
from .schema import (
    PaginaCreate, PaginaResponse, PaginaUpdate,
    CargoCreate, CargoResponse, CargoUpdate, CargoWithPaginas,
    ManagerCreate, ManagerResponse, ManagerUpdate,
    ManagerLoginRequest, ManagerLoginResponse, ManagerResetPasswordRequest
)
from .service import pagina_service, cargo_service, manager_service
from .model import Manager

router = APIRouter()

# ==================== AUTENTICAÇÃO ====================

@router.post("/auth/signup", response_model=ManagerResponse, status_code=status.HTTP_201_CREATED)
async def signup_manager(data: ManagerCreate):
    """
    Cadastra um novo manager no sistema.
    """
    # Verifica duplicatas
    existing_email = await manager_service.get_by_email(data.email)
    if existing_email:
        raise HTTPException(status_code=400, detail="Email já está em uso")
    
    manager = await manager_service.create_manager(data.dict())
    return manager


@router.post("/auth/login", response_model=ManagerLoginResponse)
async def login_manager(
    form_data: OAuth2PasswordRequestForm = Depends(),
    request: Request = None
):
    """
    Login de Manager (Administrador).
    
    - **username**: Email ou telefone do manager
    - **password**: Senha
    
    Retorna dados completos do manager incluindo cargo e páginas permitidas.
    """
    # Captura IP
    client_ip = None
    if request:
        x_forwarded_for = request.headers.get("x-forwarded-for")
        if x_forwarded_for:
            client_ip = x_forwarded_for.split(",")[0].strip()
        else:
            client_ip = request.headers.get("x-real-ip")
            if not client_ip and request.client:
                client_ip = request.client.host
    
    return await manager_service.authenticate(
        form_data.username, 
        form_data.password, 
        ip_address=client_ip
    )


@router.post("/auth/reset-password")
async def reset_password_manager(data: ManagerResetPasswordRequest):
    """
    Redefine a senha de um manager com verificação de código.
    """
    await manager_service.reset_password(data.email, data.code, data.new_password)
    return {"message": "Senha redefinida com sucesso"}


from api.v1.deps import get_current_manager

@router.get("/me", response_model=ManagerResponse)
async def get_current_manager_me(current_manager: Manager = Depends(get_current_manager)):
    """
    Retorna os dados do manager autenticado.
    
    Requer um token JWT de manager no cabeçalho Authorization.
    """
    return current_manager


# ==================== PÁGINAS ====================

@router.post("/paginas", response_model=PaginaResponse, status_code=status.HTTP_201_CREATED)
async def create_pagina(data: PaginaCreate):
    """Cria uma nova página do sistema"""
    pagina = await pagina_service.create_pagina(data.dict())
    return pagina


@router.get("/paginas", response_model=List[PaginaResponse])
async def list_paginas():
    """Lista todas as páginas disponíveis"""
    return await pagina_service.list_paginas()


@router.get("/paginas/{pagina_id}", response_model=PaginaResponse)
async def get_pagina(pagina_id: str):
    """Retorna uma página específica"""
    pagina = await pagina_service.get_by_id(pagina_id)
    if not pagina:
        raise HTTPException(status_code=404, detail="Página não encontrada")
    return pagina


@router.put("/paginas/{pagina_id}", response_model=PaginaResponse)
async def update_pagina(pagina_id: str, data: PaginaUpdate):
    """Atualiza uma página"""
    pagina = await pagina_service.update_pagina(pagina_id, data.dict(exclude_unset=True))
    if not pagina:
        raise HTTPException(status_code=404, detail="Página não encontrada")
    return pagina


@router.delete("/paginas/{pagina_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_pagina(pagina_id: str):
    """Deleta uma página"""
    success = await pagina_service.delete_pagina(pagina_id)
    if not success:
        raise HTTPException(status_code=404, detail="Página não encontrada")
    return None


# ==================== CARGOS ====================

@router.post("/cargos", response_model=CargoResponse, status_code=status.HTTP_201_CREATED)
async def create_cargo(data: CargoCreate):
    """
    Cria um novo cargo e associa páginas.
    """
    cargo = await cargo_service.create_cargo(
        data.dict(exclude={'pagina_ids'}), 
        data.pagina_ids
    )
    return cargo


@router.get("/cargos", response_model=List[CargoResponse])
async def list_cargos():
    """Lista todos os cargos ativos"""
    return await cargo_service.list_cargos()


@router.get("/cargos/{cargo_id}", response_model=CargoWithPaginas)
async def get_cargo(cargo_id: str):
    """
    Retorna um cargo com páginas populadas.
    """
    cargo = await cargo_service.get_cargo_with_paginas(cargo_id)
    if not cargo:
        raise HTTPException(status_code=404, detail="Cargo não encontrado")
    return cargo


@router.put("/cargos/{cargo_id}", response_model=CargoResponse)
async def update_cargo(cargo_id: str, data: CargoUpdate):
    """
    Atualiza um cargo e suas páginas associadas.
    """
    cargo = await cargo_service.update_cargo(
        cargo_id, 
        data.dict(exclude={'pagina_ids'}, exclude_unset=True),
        data.pagina_ids
    )
    if not cargo:
        raise HTTPException(status_code=404, detail="Cargo não encontrado")
    return cargo


@router.delete("/cargos/{cargo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_cargo(cargo_id: str):
    """Desativa um cargo (soft delete)"""
    success = await cargo_service.delete_cargo(cargo_id)
    if not success:
        raise HTTPException(status_code=404, detail="Cargo não encontrado")
    return None


# ==================== MANAGERS ====================

@router.get("/", response_model=List[ManagerResponse])
async def list_managers():
    """Lista todos os managers ativos"""
    return await manager_service.list_managers()


@router.get("/{manager_id}", response_model=ManagerResponse)
async def get_manager(manager_id: str):
    """Retorna um manager específico"""
    manager = await manager_service.get_by_id(manager_id)
    if not manager:
        raise HTTPException(status_code=404, detail="Manager não encontrado")
    return manager


@router.put("/{manager_id}", response_model=ManagerResponse)
async def update_manager(manager_id: str, data: ManagerUpdate):
    """Atualiza um manager"""
    if not Manager:
        raise HTTPException(status_code=404, detail="Manager não encontrado")
    return Manager


# ==================== GESTÃO DE ENTREGADORES (ADMIN) ====================

from modules.users.model import CourierProfile, User
from modules.users.courier_schema import CourierProfileResponse

@router.get("/couriers/pending", response_model=List[CourierProfileResponse], summary="Listar Entregadores Pendentes", description="Retorna uma lista de todos os entregadores que enviaram documentos e aguardam aprovação do Admin.")
async def list_pending_couriers(current_manager: Manager = Depends(get_current_manager)):
    """Lista todos os perfis de entregadores aguardando verificação."""
    return await CourierProfile.find({"status": "PENDING"}).all()

@router.get("/couriers/all", response_model=List[CourierProfileResponse], summary="Listar Todos Entregadores", description="Exibe todos os entregadores cadastrados no sistema, independente do status.")
async def list_all_couriers(current_manager: Manager = Depends(get_current_manager)):
    """Lista todos os entregadores do sistema."""
    return await CourierProfile.find().all()

@router.post("/couriers/{courier_id}/verify", summary="Aprovar Entregador", description="Valida os documentos e aprova o entregador para começar a operar na plataforma.")
async def verify_courier(
    courier_id: str,
    current_manager: Manager = Depends(get_current_manager)
):
    """Aprova o perfil de um entregador."""
    profile = await CourierProfile.find({"id": courier_id}).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Perfil não encontrado.")
    
    profile.status = "VERIFIED"
    await profile.save()
    
    # Notificar o usuário
    from modules.notifications.service import notification_service
    await notification_service.create_notification({
        "user_id": profile.user_id,
        "titulo": "Perfil Verificado!",
        "descricao": "Seu perfil de entregador foi aprovado. Agora você pode aceitar convites de bancadas.",
        "type": "COURIER_VERIFIED"
    })
    
    return {"status": "success", "message": "Entregador verificado com sucesso."}

@router.post("/couriers/{courier_id}/reject", summary="Rejeitar Entregador", description="Rejeita um perfil de entregador informando o motivo (ex: documentos ilegíveis).")
async def reject_courier(
    courier_id: str,
    reason: str,
    current_manager: Manager = Depends(get_current_manager)
):
    """Rejeita o perfil de um entregador."""
    profile = await CourierProfile.find({"id": courier_id}).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Perfil não encontrado.")
    
    profile.status = "REJECTED"
    await profile.save()
    
    # Notificar o usuário
    from modules.notifications.service import notification_service
    await notification_service.create_notification({
        "user_id": profile.user_id,
        "titulo": "Perfil Rejeitado",
        "descricao": f"Seu perfil de entregador não foi aprovado. Motivo: {reason}",
        "type": "COURIER_REJECTED"
    })
    
    return {"status": "success", "message": "Entregador rejeitado."}
