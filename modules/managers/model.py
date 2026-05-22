from datetime import datetime, date
from typing import Optional
from tabernacleorm import Model, StringField, DateTimeField, DateField, ForeignKey, BooleanField

class Pagina(Model):
    """
    Páginas do sistema que managers podem acessar.
    Ex: Dashboard, Usuarios, Produtos, etc.
    """
    icon: str = StringField()  # Nome do ícone (ex: "dashboard", "users")
    titulo: str = StringField()  # Nome da página
    route: str = StringField(unique=True, index=True)  # Rota da página (ex: "/dashboard")
    
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)
    
    class Meta:
        collection = "paginas"
        table = "paginas"


class Cargo(Model):
    """
    Cargos/Funções dos managers com suas permissões.
    Ex: Administrador, Gerente de Vendas, Suporte, etc.
    """
    titulo: str = StringField(unique=True, index=True)
    descricao: str = StringField()
    
    is_active: bool = BooleanField(default=True)
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)
    
    class Meta:
        collection = "cargos"
        table = "cargos"


class CargoPagina(Model):
    """
    Tabela intermediária para relacionamento many-to-many entre Cargo e Pagina.
    Define quais páginas cada cargo pode acessar.
    """
    cargo_id: str = ForeignKey(to="cargos", on_delete="CASCADE")
    pagina_id: str = ForeignKey(to="paginas", on_delete="CASCADE")
    
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    
    class Meta:
        collection = "cargo_paginas"
        table = "cargo_paginas"


class Manager(Model):
    """
    Managers/Administradores do sistema.
    Responsáveis pela gestão completa da aplicação.
    """
    nome: str = StringField()
    sobrenome: str = StringField()
    data_nascimento: datetime = DateTimeField()
    email: str = StringField(unique=True, index=True)
    telefone: str = StringField(unique=True, index=True)
    password_hash: str = StringField()
    
    cargo_id: str = ForeignKey(to="cargos", on_delete="SET NULL", nullable=True)
    
    is_active: bool = BooleanField(default=True)
    is_verified: bool = BooleanField(default=False)
    last_login: Optional[datetime] = DateTimeField(nullable=True, default=None)
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)
    
    class Meta:
        collection = "managers"
        table = "managers"
