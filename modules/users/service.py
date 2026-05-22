from .model import User
from typing import List, Optional
from datetime import datetime
from fastapi import HTTPException, status
from integrations.email.service import email_service
import math


class UserService:
    @staticmethod
    async def create_user(user_data: dict) -> User:
        from core.security import get_password_hash
        
        # Extrai a senha e faz o hash
        password = user_data.pop('password', None)
        if password:
            user_data['password_hash'] = get_password_hash(password)
        
        user = User(**user_data)
        await user.save()
        
        # Envia código de verificação automaticamente
        try:
            from modules.auth.service import auth_service
            await auth_service.generate_and_send_code(email=user.email)
            print(f"[USER] Código de verificação enviado para {user.email}")
        except Exception as e:
            print(f"[USER] ❌ Erro ao enviar código inicial: {str(e)}")
            print(f"[USER] 🔄 Realizando ROLLBACK: Deletando usuário {user.id} devido a falha no envio do e-mail.")
            try:
                await user.delete()
            except Exception as delete_error:
                print(f"[USER]  Erro crítico: Falha ao deletar usuário no rollback: {str(delete_error)}")
            
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Erro ao processar cadastro (falha no serviço de e-mail). Por favor, tente novamente mais tarde."
            )
            
        return user

    @staticmethod
    async def get_by_id(user_id: str) -> Optional[User]:
      
        return await User.find({"id":user_id}).first()

    @staticmethod
    async def get_by_email(email: str) -> Optional[User]:
        return await User.find({"email": email}).first()

    @staticmethod
    async def get_by_username(username: str) -> Optional[User]:
        return await User.find({"username": username}).first()

    @staticmethod
    async def get_by_phone(phone: str) -> Optional[User]:
        return await User.find({"phone": phone}).first()

    @staticmethod
    async def list_users() -> List[User]:
        return await User.find()

    # Mobile-side modification ------>  
    @staticmethod
    async def find_user(email: Optional[str] = None, phone: Optional[str] = None, username: Optional[str] = None) -> Optional[User]:
        if email:
            return await User.find({"email": email}).first()
        if phone:
            return await User.find({"phone": phone}).first()
        if username:
            return await User.find({"username": username}).first()
        return None
    # Mobile-side modification ------>  

    @staticmethod
    async def set_preference(user_id: str, categoria_id: str, peso: int):
        from .model import UserPreferences
        pref = await UserPreferences.find({"user_id": user_id, "categoria_id": categoria_id}).first()
        if pref:
            pref.peso = peso
            pref.updated_at = datetime.utcnow()
            await pref.save()
        else:
            pref = UserPreferences(user_id=user_id, categoria_id=categoria_id, peso=peso)
            pref.updated_at = datetime.utcnow()
            await pref.save()
        
        # Re-fetch with populate
        return await UserPreferences.find({"id": pref.id}).populate("user_id").populate("categoria_id").first()

    @staticmethod
    async def get_preferences(user_id: str):
        from .model import UserPreferences
        return await UserPreferences.find({"user_id": user_id}).populate("user_id").populate("categoria_id")
    
    @staticmethod
    def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Haversine great-circle distance in kilometres."""
        R = 6371.0
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lon2 - lon1)
        a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
        return 2 * R * math.asin(math.sqrt(a))

user_service = UserService()
