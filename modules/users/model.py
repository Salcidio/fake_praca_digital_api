from datetime import datetime
# pyrefly: ignore [missing-import]
from tabernacleorm import Model, StringField, BooleanField, DateTimeField, JSONField, ForeignKey, IntegerField, FloatField
from typing import Optional
class User(Model):
    """
    Representa um usuário no Marketplace/Rede Social.
    """
    username: str = StringField(unique=True, index=True)
    email: str = StringField(unique=True, index=True)
    full_name: str = StringField() 
    phone: Optional[str] = StringField(unique=True, index=True, nullable=True, default=None)
    profile_pic: Optional[str] = StringField(nullable=True, default=None)
    cover_pic: Optional[str] = StringField(nullable=True, default=None)
    auth_provider: str = StringField(default="local", index=True)
    
    # Redes sociais e contatos (Armazenados como JSON ou strings formatadas)
    # Por flexibilidade, vamos usar campos individuais ou dict se o ORM suportar bem
    social_links: Optional[dict] = JSONField(default={})
    professional_contacts: Optional[dict] = JSONField(default={})
    
    password_hash: str = StringField()
    bio: Optional[str] = StringField(default="", nullable=True)
    last_login: Optional[datetime] = DateTimeField(nullable=True, default=None)
    
    # Campos de auditoria
    first_login: bool = BooleanField(default=True)
    is_verified: bool = BooleanField(default=False)
    is_active: bool = BooleanField(default=True)
    is_delivery_person: bool = BooleanField(default=False)
    
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)
    
    class Meta:
        collection = "users"  # Para MongoDB
        table = "users"       # Para SQL

class LoginRecord(Model):
    """
    Registra o histórico de logins dos usuários.
    """
    user_id: str = ForeignKey(to="users", on_delete="CASCADE")
    ip_address: str = StringField()
    
    
    # Campos de auditoria
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)
    
    class Meta:
        collection = "login_history"
        table = "login_history"

class UserPreferences(Model):
    """
    Preferências do usuário por categoria.
    """
    user_id: str = ForeignKey(to="users", on_delete="CASCADE")
    categoria_id: str = ForeignKey(to="categories", on_delete="CASCADE")
    peso: int = IntegerField(default=0)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)

    class Meta:
        collection = "user_preferences"
        table = "user_preferences"

class UserAddress(Model):
    """
    Representa os endereços de entrega de um usuário.
    """
    user_id: str = ForeignKey(to="users", on_delete="CASCADE")
    name: str = StringField() # Ex: Casa, Trabalho
    street: str = StringField()
    neighborhood: str = StringField()
    city: str = StringField()
    house_number: str = StringField()
    complement: Optional[str] = StringField(nullable=True, default="")
    
    # Geolocalização
    latitude: Optional[float] = FloatField(nullable=True, default=None)
    longitude: Optional[float] = FloatField(nullable=True, default=None)
    
    is_default: bool = BooleanField(default=False)
    
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)

    class Meta:
        collection = "user_addresses"
        table = "user_addresses"

class CourierProfile(Model):
    """
    Perfil detalhado de um entregador, incluindo documentos e status.
    """
    user_id: str = ForeignKey(to="users", on_delete="CASCADE", unique=True)
    license_number: Optional[str] = StringField(nullable=True, default=None)
    vehicle_type: str = StringField(default="MOTO") # MOTO, CARRO, BIKE
    
    # Documentação (URLs de arquivos)
    # Ex: {"bi_front": "...", "bi_back": "...", "license": "..."}
    documents: dict = JSONField(default={})
    
    status: str = StringField(default="PENDING") # PENDING, VERIFIED, REJECTED
    is_online: bool = BooleanField(default=False)
    
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)

    # MOBILE_EXTENDED
    # NEW: Optional fields to support mobile requirements
    vehicle_model: Optional[str] = StringField(nullable=True,default=None)
    # Added to optimize near delivery retrivals
    latitude:Optional[str]= StringField(nullable=True,default=None)
    longitude:Optional[str]= StringField(nullable=True,default=None)
    lastLocationUpdate:datetime  =DateTimeField(auto_now=True,default=None)


    class Meta:
        collection = "courier_profiles"
        table = "courier_profiles"
