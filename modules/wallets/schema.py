from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List


# ─────────────────────────────── WALLETS ────────────────────────────────

class UserWalletResponse(BaseModel):
    id: str
    user_id: str
    saldo: float
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class BancadaWalletResponse(BaseModel):
    id: str
    bancada_id: str
    saldo: float
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ─────────────────────────────── TOP-UP ─────────────────────────────────

class TopUpCreate(BaseModel):
    metodo: str = Field(..., description="Método de pagamento: 'emis' ou 'bank_transfer'")
    valor: float = Field(..., gt=0, description="Valor a carregar em AOA")
    referencia: Optional[str] = Field(
        None,
        description="Referência do comprovativo bancário ou código EMIS do utilizador"
    )


class TopUpApproveRequest(BaseModel):
    notas_admin: Optional[str] = None


class TopUpRejectRequest(BaseModel):
    notas_admin: str = Field(..., description="Motivo da rejeição (obrigatório)")


class TopUpResponse(BaseModel):
    id: str
    user_id: str
    wallet_id: str
    metodo: str
    valor: float
    referencia: Optional[str] = None
    emis_referencia: Optional[str] = None
    comprovativo_url: Optional[str] = None
    status: str
    notas_admin: Optional[str] = None
    aprovado_por: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ─────────────────────────────── TRANSACTIONS ───────────────────────────

class TransactionResponse(BaseModel):
    id: str
    tipo: str
    origem: str
    wallet_id: str
    valor: float
    saldo_antes: float
    saldo_depois: float
    descricao: str
    referencia_id: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ─────────────────────────────── PAYMENT METHODS ───────────────────────

class PaymentMethodCreate(BaseModel):
    titulo: str
    payment_key: str
    logo_url: Optional[str] = None
    is_active: bool = True

class PaymentMethodResponse(BaseModel):
    id: str
    titulo: str
    payment_key: str
    logo_url: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
