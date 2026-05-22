from .model import Chat, Message
from .schema import MessageCreateRequest
from datetime import datetime
from typing import List, Optional

class ChatService:
    @staticmethod
    async def create_or_get_chat(cliente_id: str, bancada_id: str) -> Chat:
        # Check if chat exists
        chat = await Chat.find({
            "cliente_id": cliente_id,
            "bancada_id": bancada_id
        }).first()
        
        if not chat:
            chat = Chat(cliente_id=cliente_id, bancada_id=bancada_id)
            await chat.save()
            
        return chat
    
    @staticmethod
    async def list_chats_by_user(cliente_id: str) -> List[Chat]:
        chats = await Chat.find({"cliente_id": cliente_id}).all()
        return await ChatService._populate_chats(chats)

    @staticmethod
    async def list_chats_by_bancada(bancada_id: str) -> List[Chat]:
        chats = await Chat.find({"bancada_id": bancada_id}).all()
        return await ChatService._populate_chats(chats)

    @staticmethod
    async def _populate_chats(chats: List[Chat]) -> List[Chat]:
        from modules.users.model import User
        from modules.bancadas.model import Bancada
        
        if not chats:
            return chats

        # Naive population setup for users and bancadas
        for chat in chats:
            # Fetch last message
            last_msg = await Message.find({"chat_id": str(chat.id)}).sort("-created_at").first()
            if last_msg:
                # Need to attach it somehow manually, or just define it on the object
                setattr(chat, "last_message", last_msg)
            
            # Unread count could be calculated here
            # set user / bancada objects manually to let Pydantic extract them
            user_obj = await User.find({"id": str(chat.cliente_id)}).first()
            if user_obj:
                setattr(chat, "cliente", {
                    "id": str(user_obj.id),
                    "name": getattr(user_obj, "full_name", ""),
                    "avatar": getattr(user_obj, "profile_pic", None)
                })
                
            bancada_obj = await Bancada.find({"id": str(chat.bancada_id)}).first()
            if bancada_obj:
                setattr(chat, "bancada", {
                    "id": str(bancada_obj.id),
                    "name": getattr(bancada_obj, "name", ""),
                    "logo": getattr(bancada_obj, "logo", None)
                })
                
        # Sort by latest message
        def get_last_date(c):
            if hasattr(c, "last_message") and getattr(c, "last_message"):
                return c.last_message.created_at
            return c.created_at
            
        chats.sort(key=get_last_date, reverse=True)
        return chats

    @staticmethod
    async def send_message(
        chat_id: str,
        sender_id: str,
        sender_type: str,
        text: str = "",
        media_url: Optional[str] = None,
        story_id: Optional[str] = None
    ) -> Message:
        chat = await Chat.find({"id": chat_id}).first()
        if not chat:
            return None
            
        message = Message(
            chat_id=chat_id,
            sender_id=sender_id,
            sender_type=sender_type,
            text=text,
            media_url=media_url,
            story_id=story_id
        )
        await message.save()
        
        # Update chat last_message_at
        chat.last_message_at = datetime.utcnow()
        await chat.save()
        
        populated_msg = await ChatService.get_message_with_populates(str(message.id))
        
        # Broadcast via WebSockets
        try:
            from core.socket_manager import manager
            # Use exclude_unset=True se formos utilizar model_dump no futuro, mas aqui temos objeto
            msg_dict = {
                "id": str(populated_msg.id),
                "chat_id": populated_msg.chat_id,
                "sender_id": populated_msg.sender_id,
                "sender_type": populated_msg.sender_type,
                "text": populated_msg.text,
                "media_url": getattr(populated_msg, "media_url", None),
                "story_id": populated_msg.story_id,
                "is_read": populated_msg.is_read,
                "created_at": populated_msg.created_at.isoformat() if populated_msg.created_at else None,
                "sender_data": getattr(populated_msg, "sender_data", None),
                "story_data": getattr(populated_msg, "story_data", None)
            }
            await manager.broadcast_to_chat(chat_id, {
                "event": "NEW_MESSAGE",
                "data": msg_dict
            })
        except Exception as e:
            print(f"WS Broadcast Error: {e}")
            
        return populated_msg

    @staticmethod
    async def list_messages(chat_id: str, limit: int = 50, skip: int = 0) -> List[Message]:
        messages = await Message.find({"chat_id": chat_id}).sort("-created_at").skip(skip).limit(limit).all()
        # Sort chronologically again for the frontend
        messages.sort(key=lambda m: m.created_at)
        
        populated = []
        for msg in messages:
            populated.append(await ChatService.get_message_with_populates(str(msg.id), msg))
            
        return populated

    @staticmethod
    async def get_message_with_populates(message_id: str, msg_instance: Optional[Message] = None) -> Message:
        msg = msg_instance or await Message.find({"id": message_id}).first()
        if not msg:
            return None
            
        from modules.users.model import User
        from modules.bancadas.model import BancadaMember
        from modules.stories.model import Story

        # Populate Sender Data
        if msg.sender_type == "USER":
            u = await User.find({"id": msg.sender_id}).first()
            if u:
                setattr(msg, "sender_data", {
                    "id": str(u.id),
                    "name": getattr(u, "full_name", "User"),
                    "avatar": getattr(u, "profile_pic", None)
                })
        elif msg.sender_type == "MEMBER":
            m = await BancadaMember.find({"id": msg.sender_id}).populate("user_id").first()
            if m and getattr(m, "user_id"):
                setattr(msg, "sender_data", {
                    "id": str(m.id),
                    "name": getattr(m.user_id, "full_name", "Bancada Member"),
                    "role": getattr(m, "role", "Staff"),
                    "avatar": getattr(m.user_id, "profile_pic", None)
                })

        # Populate Story Data
        if msg.story_id:
            s = await Story.find({"id": str(msg.story_id)}).first()
            if s:
                setattr(msg, "story_data", {
                    "id": str(s.id),
                    "media_url": getattr(s, "media_url", None),
                    "story_type": getattr(s, "story_type", "IMAGE"),
                    "text_content": getattr(s, "text_content", None)
                })
                
        return msg

    @staticmethod
    async def get_unread_count(user_id: str) -> int:
        # Busca todas as conversas do utilizador
        chats = await Chat.find({"cliente_id": user_id}).all()
        total = 0
        for chat in chats:
            # Conta mensagens não lidas onde o remetente não é o próprio utilizador (USER)
            count = await Message.find({
                "chat_id": str(chat.id),
                "is_read": False,
                "sender_type": "MEMBER" # Mensagens vindo da bancada
            }).count()
            total += count
        return total

    @staticmethod
    async def get_unread_count_for_bancada(bancada_id: str) -> int:
        # Busca todas as conversas da bancada
        chats = await Chat.find({"bancada_id": bancada_id}).all()
        total = 0
        for chat in chats:
            # Conta mensagens não lidas enviadas por clientes (USER)
            count = await Message.find({
                "chat_id": str(chat.id),
                "is_read": False,
                "sender_type": "USER"
            }).count()
            total += count
        return total

chat_service = ChatService()
