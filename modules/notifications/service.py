from .model import Notification
from typing import List, Optional

class NotificationService:
    @staticmethod
    async def create_notification(data: dict) -> Notification:
        """Cria uma nova notificação."""
        notification = Notification(**data)
        await notification.save()
        return notification

    @staticmethod
    async def get_user_notifications(
        user_id: str, 
        unread_only: bool = False,
        skip: int = 0,
        limit: int = 50
    ) -> List[Notification]:
        """Retorna as notificações de um usuário com paginação."""
        filters = {"user_id": user_id}
        if unread_only:
            filters["read"] = False
        
        # O tabernacleorm suporta encadeamento se o find retornar uma query
        return await Notification.find(filters).skip(skip).limit(limit).sort("-created_at").populate("user_id").all()

    @staticmethod
    async def mark_as_read(notification_id: str) -> Optional[Notification]:
        """Marca uma notificação como lida."""
        notification = await Notification.find({"id": notification_id}).first()
        if notification:
            notification.read = True
            await notification.save()
        return notification

    @staticmethod
    async def mark_all_as_read(user_id: str):
        """Marca todas as notificações de um usuário como lidas."""
        notifications = await Notification.find({"user_id": user_id, "read": False})
        for notification in notifications:
            notification.read = True
            await notification.save()

    @staticmethod
    async def delete_notification(notification_id: str) -> bool:
        """Deleta uma notificação."""
        notification = await Notification.find({"id": notification_id}).first()
        if notification:
            await notification.delete()
            return True
        return False

notification_service = NotificationService()
