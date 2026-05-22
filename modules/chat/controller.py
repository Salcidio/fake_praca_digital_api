from fastapi import APIRouter, HTTPException, Depends
from typing import List
from .service import chat_service
from .schema import ChatResponse, MessageResponse, MessageCreateRequest
from api.v1.deps import get_current_user_id

router = APIRouter()

@router.get("/user", response_model=List[ChatResponse])
@router.get("/", response_model=List[ChatResponse])
async def list_user_chats(user_id: str = Depends(get_current_user_id)):
    """Lista as conversas do utilizador (Cliente)"""
    return await chat_service.list_chats_by_user(user_id)

@router.get("/unread-count")
async def get_unread_count(user_id: str = Depends(get_current_user_id)):
    """Retorna o total de mensagens não lidas do utilizador (Cliente)"""
    count = await chat_service.get_unread_count(user_id)
    return {"count": count}

@router.get("/unread-count/bancada/{bancada_id}")
async def get_bancada_unread_count(bancada_id: str, _ = Depends(get_current_user_id)):
    """Retorna o total de mensagens não lidas pendentes para a bancada (Staff)"""
    count = await chat_service.get_unread_count_for_bancada(bancada_id)
    return {"count": count}

@router.get("/bancada/{bancada_id}", response_model=List[ChatResponse])
async def list_bancada_chats(bancada_id: str, _ = Depends(get_current_user_id)):
    """Lista as conversas da Bancada (apenas para membros, assumindo middleware/validação futura)"""
    return await chat_service.list_chats_by_bancada(bancada_id)

@router.post("/start/{bancada_id}", response_model=ChatResponse)
async def start_chat_with_bancada(bancada_id: str, user_id: str = Depends(get_current_user_id)):
    """Inicia ou obtém uma conversa existente entre um Cliente e uma Bancada"""
    chat = await chat_service.create_or_get_chat(cliente_id=user_id, bancada_id=bancada_id)
    return chat

@router.get("/{chat_id}/messages", response_model=List[MessageResponse])
async def get_chat_messages(chat_id: str, skip: int = 0, limit: int = 50, _ = Depends(get_current_user_id)):
    """Histórico de mensagens da conversa"""
    return await chat_service.list_messages(chat_id, limit=limit, skip=skip)

@router.post("/{chat_id}/message/user", response_model=MessageResponse)
async def send_message_as_user(
    chat_id: str, 
    msg_data: MessageCreateRequest, 
    user_id: str = Depends(get_current_user_id)
):
    """Cliente envia mensagem para a Bancada, opcionalmente com tag a um Story e media_url"""
    message = await chat_service.send_message(
        chat_id=chat_id,
        sender_id=user_id,
        sender_type="USER",
        text=msg_data.text,
        media_url=msg_data.media_url,
        story_id=msg_data.story_id
    )
    if not message:
        raise HTTPException(status_code=404, detail="Chat not found")
        
    return message

@router.post("/{chat_id}/message/bancada/{member_id}", response_model=MessageResponse)
async def send_message_as_bancada(
    chat_id: str,
    member_id: str,
    msg_data: MessageCreateRequest,
    _ = Depends(get_current_user_id)
):
    """Bancada (staff member) responde ao Cliente"""
    message = await chat_service.send_message(
        chat_id=chat_id,
        sender_id=member_id,
        sender_type="MEMBER",
        text=msg_data.text,
        media_url=msg_data.media_url,
        story_id=msg_data.story_id
    )
    if not message:
        raise HTTPException(status_code=404, detail="Chat not found")
        
    return message

from fastapi import UploadFile, File, Form
from core.storage import storage_service
import uuid
import os
from core.watermark import add_watermark_to_image, add_watermark_to_video

@router.post("/{chat_id}/message/media/user", response_model=MessageResponse)
async def send_media_message_as_user(
    chat_id: str,
    file: UploadFile = File(...),
    text: str = Form(""),
    story_id: str = Form(None),
    user_id: str = Depends(get_current_user_id)
):
    """Cliente envia imagem/video no chat"""
    filename = f"chats/{chat_id}/{uuid.uuid4()}_{file.filename}"
    content = await file.read()
    
    url = await storage_service.upload_file(content, filename, file.content_type)
    if not url:
        raise HTTPException(status_code=500, detail="Failed to upload file")

    message = await chat_service.send_message(
        chat_id=chat_id,
        sender_id=user_id,
        sender_type="USER",
        text=text,
        media_url=url,
        story_id=story_id
    )
    if not message:
        raise HTTPException(status_code=404, detail="Chat not found")
    return message

@router.post("/{chat_id}/message/media/bancada/{member_id}", response_model=MessageResponse)
async def send_media_message_as_bancada(
    chat_id: str,
    member_id: str,
    file: UploadFile = File(...),
    text: str = Form(""),
    story_id: str = Form(None),
    _ = Depends(get_current_user_id)
):
    """Bancada envia imagem/video no chat"""
    filename = f"chats/{chat_id}/{uuid.uuid4()}_{file.filename}"
    content = await file.read()
    
    # Adicionar watermark se for bancada enviando
    try:
        logo_path = os.path.join("assets", "logo_praca.png")
        if file.content_type.startswith("video") or file.content_type.startswith("audio"):
            content = await add_watermark_to_video(content, logo_path)
        elif file.content_type.startswith("image") or file.content_type in ["image/heic", "image/heif"]:
            content = add_watermark_to_image(content, logo_path)
    except Exception as e:
        print(f"Erro ao processar mídia chat: {e}")

    url = await storage_service.upload_file(content, filename, file.content_type)
    if not url:
        raise HTTPException(status_code=500, detail="Failed to upload file")

    message = await chat_service.send_message(
        chat_id=chat_id,
        sender_id=member_id,
        sender_type="MEMBER",
        text=text,
        media_url=url,
        story_id=story_id
    )
    if not message:
        raise HTTPException(status_code=404, detail="Chat not found")
    return message
