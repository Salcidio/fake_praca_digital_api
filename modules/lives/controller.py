from datetime import datetime
import httpx
from fastapi import APIRouter, Depends, HTTPException, status, File, UploadFile
from typing import List
from core.config import settings
from .schema import (
    LiveCreate, LiveResponse, LivePlayback, 
    StreamKeyValidation, LiveStatusUpdate,
    MessageResponse, MessageCreate, 
    ReactionCreate, ReactionResponse
)
from .model import IngestType
from .service import live_service
from modules.bancadas.service import bancada_service
from integrations.live_server import live_server_client
from core.storage import storage_service
from api.v1.deps import get_current_user_id


router = APIRouter()

@router.post("/", response_model=LiveResponse, status_code=status.HTTP_201_CREATED, response_model_by_alias=True)
async def create_live(
    data: LiveCreate,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Cria uma nova live. Apenas membros da bancada podem criar.
    """
    # Valida permissão do membro na bancada
    role = await bancada_service.get_user_role(data.bancadaId, current_user_id)
    if not role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não é membro desta bancada."
        )
    
    # Prepara dados para criação
    live_data = data.dict(exclude={"produtos"})
    # Normaliza nomes de campos para o modelo (bancadaId -> bancada_id)
    live_data["bancada_id"] = live_data.pop("bancadaId")
    live_data["member_id"] = live_data.pop("memberId")
    
    try:
        live = await live_service.create_live(live_data, produtos=data.produtos)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    return await live_service.populate_extra_info(live)


@router.get("/feed/active", response_model=List[LiveResponse], response_model_by_alias=True)
async def get_active_feed():
    """
    Retorna o feed de todas as lives que estão EM DIRETO agora.
    """
    lives = await live_service.list_active()
    return [await live_service.populate_extra_info(live) for live in lives]

@router.post("/{liveId}/start", response_model=LiveResponse, response_model_by_alias=True)
async def start_live(
    liveId: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Marca a live como LIVE e inicia o processo de transmissão.
    """
    live = await live_service.get_by_id(liveId)
    if not live:
        raise HTTPException(status_code=404, detail="Live não encontrada.")
    
    # Verifica permissão
    role = await bancada_service.get_user_role(live.bancada_id, current_user_id)
    if not role:
        raise HTTPException(status_code=403, detail="Sem permissão para iniciar a live.")
    
    updated_live = await live_service.start_live(liveId)
    
    # Notifica o Live Server (Node.js)
    await live_server_client.notify_start(liveId, updated_live.stream_key)
    
    return await live_service.populate_extra_info(updated_live)

@router.get("/{liveId}", response_model=LiveResponse, response_model_by_alias=True)
async def get_live(liveId: str):
    """
    Retorna detalhes de uma live específica.
    """
    live = await live_service.get_by_id(liveId)
    if not live:
        raise HTTPException(status_code=404, detail="Live não encontrada.")
    
    return await live_service.populate_extra_info(live)


@router.get("/{liveId}/playback", response_model=LivePlayback) # snowflake
async def get_playback(
    liveId: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Obtém informações de playback para expectadores ou credenciais de publicação para o host.
    """
    live = await live_service.get_by_id(liveId)
    if not live:
        raise HTTPException(status_code=404, detail="Live não encontrada.")
    
    # Determina o papel (Host ou Viewer)
    role = "viewer"
    
    from modules.bancadas.model import BancadaMember
    from modules.bancadas.service import bancada_service
    
    # 1. Verifica se o usuário é o membro específico da live
    member = await BancadaMember.find({"id": live.member_id}).first()
    if member and str(member.user_id) == str(current_user_id):
        role = "publisher"

    # 2. SE ainda for viewer, verifica se é OWNER/ADMIN da bancada inteira
    if role == "viewer":
        user_role = await bancada_service.get_user_role(live.bancada_id, current_user_id)
        if user_role in ["OWNER", "ADMIN"]:
            role = "publisher"

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{settings.LIVE_SERVER_URL}/api/lives/{liveId}/playback")
            resp.raise_for_status()
            playback_data = resp.json()
            
            # Gera token com o papel correto (Alinhado com schema do Node.js)
            from core.security import create_access_token
            playback_data["token"] = create_access_token(
                subject=current_user_id, 
                extra_data={
                    "userId": current_user_id, 
                    "liveId": liveId, 
                    "role": role
                }
            )
            
            return playback_data
    except Exception as e:
        # Fallback manual
        from core.security import create_access_token
        is_webrtc = live.ingest_type == IngestType.BROWSER
        return {
            "protocol": "WEBRTC" if is_webrtc else "HLS",
            "room": f"room_live_{liveId}",
            "token": create_access_token(
                subject=current_user_id,
                extra_data={
                    "userId": current_user_id, 
                    "liveId": liveId, 
                    "role": role
                }
            ) if is_webrtc else None,
            "url": f"{settings.LIVE_SERVER_URL}/hls/{liveId}.m3u8" if not is_webrtc else None
        }
    


@router.post("/{liveId}/finish", response_model=LiveResponse, response_model_by_alias=True)
async def finish_live(
    liveId: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Finaliza a live.
    """
    live = await live_service.get_by_id(liveId)
    if not live:
        raise HTTPException(status_code=404, detail="Live não encontrada.")
    
    role = await bancada_service.get_user_role(live.bancada_id, current_user_id)
    if not role:
        raise HTTPException(status_code=403, detail="Sem permissão.")
    
    updated_live = await live_service.finish_live(liveId)
    
    # Notifica o Live Server para limpar recursos
    await live_server_client.notify_stop(liveId)

    
    return await live_service.populate_extra_info(updated_live)

@router.get("/bancada/{bancadaId}", response_model=List[LiveResponse], response_model_by_alias=True)
async def list_bancada_lives(bancadaId: str):
    """
    Lista todas as lives de uma bancada (Ativas e Passadas).
    """
    lives = await live_service.list_by_bancada(bancadaId)
    return [await live_service.populate_extra_info(live) for live in lives]

@router.get("/bancada/{bancadaId}/history", response_model=List[LiveResponse], response_model_by_alias=True)
async def list_bancada_history(bancadaId: str):
    """
    Lista histórico de lives finalizadas de uma bancada.
    """
    lives = await live_service.list_history(bancadaId)
    return [await live_service.populate_extra_info(live) for live in lives]


@router.post("/{liveId}/stars", response_model=ReactionResponse)
async def add_stars(
    liveId: str, 
    data: ReactionCreate,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Envia estrelas (reações) para a live.
    """
    await live_service.add_reaction(liveId, current_user_id, count=data.count)
    stats = await live_service.get_live_stats(liveId)
    
    # Notifica o Live Server para broadcast
    await live_server_client.notify_reaction(
        liveId, 
        current_user_id, 
        reaction_type="STAR", 
        total_count=stats["total_stars"]
    )
    
    return {
        "liveId": liveId,
        "totalStars": stats["total_stars"]
    }


@router.get("/{liveId}/chat", response_model=List[MessageResponse])
async def get_live_chat(liveId: str):
    """
    Recupera o histórico de chat de uma live.
    """
    messages = await live_service.get_messages(liveId)
    return messages

# --- Integração com Live Server (Node.js) ---

@router.post("/validate-stream-key")
async def validate_stream_key(data: StreamKeyValidation):
    """
    Valida uma stream key vinda do Node.js (RTMP).
    """
    parts = data.stream_key.split("_")
    if len(parts) != 3 or parts[0] != "live":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid stream key format")
    
    live_id = parts[1]
    secret = parts[2]
    
    live = await live_service.get_by_id(live_id)
    if not live or live.stream_key != data.stream_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired stream key")
    
    return {"valid": True, "liveId": live_id}

@router.post("/{liveId}/status")
async def update_live_status(liveId: str, data: LiveStatusUpdate):
    """
    Atualiza o status da live baseado em eventos do Node.js.
    """
    live = await live_service.get_by_id(liveId)
    if not live:
        raise HTTPException(status_code=404, detail="Live não encontrada.")
    
    if data.event == "STREAM_STARTED":
        await live_service.start_live(liveId)
    elif data.event == "STREAM_STOPPED":
        await live_service.finish_live(liveId)
    
    return {"status": "updated"}

@router.post("/{liveId}/webhook/chat")
async def chat_webhook(liveId: str, data: dict):
    """
    Webhook chamado pelo Node.js para salvar mensagens no histórico.
    Desta forma, o chat é real-time no Node, mas persistente no FastAPI.
    """
    user_id = data.get("userId")
    content = data.get("content")
    
    if not user_id or not content:
        raise HTTPException(status_code=400, detail="userId e content são obrigatórios.")
        
    message = await live_service.add_message(liveId, user_id, content)
    return {"status": "saved", "messageId": str(message.id)}

@router.post("/{liveId}/recording")
async def upload_recording(liveId: str, file: UploadFile = File(...)):
    """
    Recebe o arquivo gravado do Node.js e faz o upload para o B2.
    """
    try:
        live = await live_service.get_by_id(liveId)
        if not live:
            raise HTTPException(status_code=404, detail="Live não encontrada.")
            
        content = await file.read()
        file_name = f"recordings/{liveId}_{int(datetime.utcnow().timestamp())}.mp4"
        
        # Upload para o B2 usando o serviço centralizado (core.storage)
        recording_url = await storage_service.upload_file(content, file_name, file.content_type)
        
        if not recording_url:
            raise HTTPException(status_code=500, detail="Falha ao salvar gravação no storage.")
            
        # Atualiza a live com a URL da gravação
        live.recording_url = recording_url
        await live.save()
        
        return {"status": "uploaded", "url": recording_url}
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        print(f"ERROR in upload_recording: {e}")
        raise HTTPException(status_code=500, detail=f"Erro ao processar gravação: {str(e)}")

