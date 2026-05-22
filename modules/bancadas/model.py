from datetime import datetime
from typing import Optional, List, Union, Any
from tabernacleorm import Model, StringField, BooleanField, DateTimeField, JSONField, TextField, ForeignKey, IntegerField
from pydantic import field_validator

class Category(Model):
    """
    Categorias de bancadas, cadastradas por administradores.
    """
    name: str = StringField(unique=True, index=True)
    icon: Optional[str] = StringField(nullable=True, default=None)
    is_active: bool = BooleanField(default=True)
    
    class Meta:
        collection = "categories"
        table = "categories"

class Bancada(Model):
    """
    Representa uma Bancada (Página de Vendas/Período) na Praça Digital.
    """
    name: str = StringField(index=True)
    slug: str = StringField(unique=True, index=True)
    description: str = TextField(default="")
    category_id: str = ForeignKey(to="categories", on_delete="CASCADE")
    owner_id: str = ForeignKey(to="users", on_delete="CASCADE") # Dono da bancada
    
    # Branding
    logo: Optional[str] = StringField(nullable=True, default=None)
    cover: Optional[str] = StringField(nullable=True, default=None)
    
    # Contatos e Social (Array para múltiplos contatos)
    contacts: Union[List[dict], dict, None] = JSONField(default=[])
    social_links: dict = JSONField(default={})
    
    # Auditoria e Status
    is_verified: bool = BooleanField(default=False)
    is_active: bool = BooleanField(default=True)
    views_count: int = IntegerField(default=0)
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)
     
    class Meta:
        collection = "bancadas"
        table = "bancadas"

class BancadaAddress(Model):
    """
    Endereços vinculados a uma bancada.
    """
    bancada_id: str = ForeignKey(to="bancadas", on_delete="CASCADE")
    name: str = StringField() # Ex: Loja Principal, Depósito
    description: str = TextField() # Endereço completo, observações
    
    class Meta:
        collection = "bancada_addresses"
        table = "bancada_addresses"

class BancadaMember(Model):
    """
    Relaciona usuários às bancadas com permissões específicas.
    """
    bancada_id: str = ForeignKey(to="bancadas", on_delete="CASCADE")
    user_id: str = ForeignKey(to="users", on_delete="CASCADE")
    role: str = StringField(default="MEMBER") # OWNER, ADMIN, MEMBER
    
    # Auditoria
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)
    
    class Meta:
        collection = "bancada_members"
        table = "bancada_members"

class BancadaFollow(Model):
    """
    Representa o vínculo de um seguidor com uma bancada.
    """
    bancada_id: str = ForeignKey(to="bancadas", on_delete="CASCADE")
    user_id: str = ForeignKey(to="users", on_delete="CASCADE")
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)

    class Meta:
        collection = "bancada_follows"
        table = "bancada_follows"

class BancadaInvitation(Model):
    """
    Representa um convite pendente para um usuário gerir uma bancada.
    """
    bancada_id: str = ForeignKey(to="bancadas", on_delete="CASCADE")
    user_id: str = ForeignKey(to="users", on_delete="CASCADE")
    role: str = StringField(default="MEMBER") # ADMIN, MEMBER
    status: str = StringField(default="PENDING") # PENDING, ACCEPTED, REJECTED
    
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)

    class Meta:
        collection = "bancada_invitations"
        table = "bancada_invitations"

class WithdrawalMethod(Model):
    """
    Coordenadas bancárias para a bancada realizar levantamentos (saques).
    """
    bancada_id: str = ForeignKey(to="bancadas", on_delete="CASCADE")
    bank_name: str = StringField()
    account_number: str = StringField()
    iban: str = StringField()
    holder_name: str = StringField()
    is_active: bool = BooleanField(default=True)
    
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)

    class Meta:
        collection = "withdrawal_methods"
        table = "withdrawal_methods"

class BancadaVisit(Model):
    """
    Regista uma visita única de um utilizador a uma bancada por dia.
    Garante que views_count só é incrementado 1 vez por utilizador/dia (UTC).
    """
    bancada_id: str = ForeignKey(to="bancadas", on_delete="CASCADE")
    user_id: Optional[str] = StringField(nullable=True, default=None) # None = visitante anónimo
    visit_date: str = StringField(index=True) # Formato: "YYYY-MM-DD" (UTC)

    created_at: datetime = DateTimeField(auto_now_add=True, default=None)

    class Meta:
        collection = "bancada_visits"
        table = "bancada_visits"

class BancadaDeliveryPerson(Model):
    """
    Relaciona utilizadores (entregadores) a bancadas específicas.
    Uma bancada pode ter vários entregadores.
    """
    bancada_id: str = ForeignKey(to="bancadas", on_delete="CASCADE")
    user_id: str = ForeignKey(to="users", on_delete="CASCADE")
    status: str = StringField(default="PENDING") # PENDING, ACCEPTED
    is_active: bool = BooleanField(default=True)
    
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)

    class Meta:
        collection = "bancada_delivery_people"
        table = "bancada_delivery_people"

