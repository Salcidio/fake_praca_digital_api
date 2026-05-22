from datetime import datetime
from typing import Optional
from tabernacleorm import (
    Model, StringField, FloatField, BooleanField,
    DateTimeField, ForeignKey, TextField
)


class UserWallet(Model):
    """Carteira do utilizador — saldo em AOA."""
    user_id: str = ForeignKey(to="users", on_delete="CASCADE")
    saldo: float = FloatField(default=0.0)
    is_active: bool = BooleanField(default=True)
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)

    class Meta:
        collection = "user_wallets"
        table = "user_wallets"


class BancadaWallet(Model):
    """Carteira da bancada — recebe os valores das compras."""
    bancada_id: str = ForeignKey(to="bancadas", on_delete="CASCADE")
    saldo: float = FloatField(default=0.0)
    card_number: str = StringField(unique=True, index=True, nullable=True) # ID de 16 dígitos
    is_active: bool = BooleanField(default=True)
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)

    class Meta:
        collection = "bancada_wallets"
        table = "bancada_wallets"

class WithdrawalRequest(Model):
    """
    Pedido de levantamento (saque) de uma bancada.
    Estados: pending, approved, done, rejected
    """
    bancada_id: str = ForeignKey(to="bancadas", on_delete="CASCADE")
    wallet_id: str = ForeignKey(to="bancada_wallets", on_delete="CASCADE")
    method_id: str = ForeignKey(to="withdrawal_methods", on_delete="CASCADE")
    amount: float = FloatField()
    status: str = StringField(default="pending") # pending, approved, done, rejected
    
    notes: Optional[str] = TextField(nullable=True, default=None)
    processed_at: Optional[datetime] = DateTimeField(nullable=True, default=None)
    processed_by: Optional[str] = StringField(nullable=True, default=None) # Admin user ID

    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)

    class Meta:
        collection = "withdrawal_requests"
        table = "withdrawal_requests"


class TopUpRequest(Model):
    """
    Pedido de carregamento da carteira do utilizador.
    Suporta dois métodos: EMIS Angola e Comprovativo Bancário.
    Fluxo: pending → approved/rejected por manager.
    """
    user_id: str = ForeignKey(to="users", on_delete="CASCADE")
    wallet_id: str = StringField()  # ID da UserWallet associada

    # Método de pagamento
    metodo: str = StringField()  # "emis" | "bank_transfer"
    valor: float = FloatField()

    # Dados do pagamento
    referencia: Optional[str] = StringField(nullable=True, default=None)
    # Referência EMIS gerada pelo sistema — o utilizador paga com este número
    emis_referencia: Optional[str] = StringField(nullable=True, default=None)
    # URL do ficheiro de comprovativo (banco/EMIS) enviado pelo utilizador
    comprovativo_url: Optional[str] = StringField(nullable=True, default=None)

    # Estado do pedido
    status: str = StringField(default="pending")  # pending | approved | rejected
    
    # AppyPay specific
    appypay_id: Optional[str] = StringField(nullable=True, default=None)
    appypay_status: Optional[str] = StringField(nullable=True, default=None)

    notas_admin: Optional[str] = TextField(nullable=True, default=None)
    aprovado_por: Optional[str] = StringField(nullable=True, default=None)  # manager_id

    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)

    class Meta:
        collection = "topup_requests"
        table = "topup_requests"


class Transaction(Model):
    """
    Registo imutável de todas as movimentações financeiras.
    Funciona como ledger — nunca é apagado.
    """
    # Contexto
    tipo: str = StringField()
    # credit | debit | sale | commission | refund
    origem: str = StringField()          # "user" | "bancada"
    wallet_id: str = StringField()       # ID de UserWallet ou BancadaWallet

    valor: float = FloatField()
    saldo_antes: float = FloatField()
    saldo_depois: float = FloatField()

    descricao: str = StringField()       # Texto legível para o utilizador
    referencia_id: Optional[str] = StringField(nullable=True, default=None)
    # ID do TopUpRequest, encomenda, etc.

    created_at: datetime = DateTimeField(auto_now_add=True, default=None)

    class Meta:
        collection = "transactions"
        table = "transactions"


class PaymentMethod(Model):
    """Métodos de pagamento disponíveis para carregamento."""
    titulo: str = StringField()
    payment_key: str = StringField(unique=True) # Ex: "MULTICAIXA", "APP_POCKET", etc. normalmente eles virão com um id esse é que deve ser colocado no corpo da requisição POST
    logo_url: Optional[str] = StringField(nullable=True, default=None)
    is_active: bool = BooleanField(default=True)
    
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)

    class Meta:
        collection = "payment_methods"
        table = "payment_methods"
