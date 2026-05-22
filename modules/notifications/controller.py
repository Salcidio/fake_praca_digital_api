from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional
from .schema import NotificationResponse, NotificationCreate
from .service import notification_service
from api.v1.deps import get_current_user_id

router = APIRouter()

@router.get("/")
async def get_notifications(
    unread_only: bool = False,
    skip: int = 0,
    limit: int = 50,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Retorna todas as notificações do usuário autenticado.
    Query param 'unread_only=true' para retornar apenas não lidas.
    Suporta paginação via skip e limit.
    """
    paginated_items = await notification_service.get_user_notifications(
        current_user_id, unread_only, skip, limit
    )
    
    from .model import Notification
    total = await Notification.find({"user_id": current_user_id}).count()
    if unread_only:
        total = await Notification.find({"user_id": current_user_id, "read": False}).count()
    
    return {
        "items": paginated_items,
        "total": total,
        "skip": skip,
        "limit": limit,
        "has_more": (skip + limit) < total
    }

@router.post("/{notification_id}/read", response_model=NotificationResponse)
async def mark_notification_as_read(
    notification_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Marca uma notificação específica como lida.
    """
    notification = await notification_service.mark_as_read(notification_id)
    if not notification:
        raise HTTPException(status_code=404, detail="Notificação não encontrada.")
    
    # Verifica se a notificação pertence ao usuário
    if notification.user_id != current_user_id:
        raise HTTPException(status_code=403, detail="Sem permissão para acessar esta notificação.")
    
    return notification

@router.post("/mark-all-read", status_code=status.HTTP_204_NO_CONTENT)
async def mark_all_as_read(current_user_id: str = Depends(get_current_user_id)):
    """
    Marca todas as notificações do usuário como lidas.
    """
    await notification_service.mark_all_as_read(current_user_id)

@router.delete("/{notification_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_notification(
    notification_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Deleta uma notificação.
    """
    # Verifica se a notificação existe e pertence ao usuário
    from .model import Notification
    notification = await Notification.find({"id": notification_id}).first()
    if not notification:
        raise HTTPException(status_code=404, detail="Notificação não encontrada.")
    
    if notification.user_id != current_user_id:
        raise HTTPException(status_code=403, detail="Sem permissão para deletar esta notificação.")
    
    await notification_service.delete_notification(notification_id)
