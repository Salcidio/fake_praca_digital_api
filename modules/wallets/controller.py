from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status, Header
from typing import List, Optional
from .service import user_wallet_service, bancada_wallet_service
from .schema import (
    UserWalletResponse, BancadaWalletResponse,
    TopUpCreate, TopUpResponse, TopUpApproveRequest, TopUpRejectRequest,
    TransactionResponse,
)
from api.v1.deps import get_current_user_id, get_current_manager
from modules.bancadas.service import bancada_service
from core.storage import storage_service
import uuid

router = APIRouter()


# ═══════════════════════════════════════════════════
# CARTEIRA DO UTILIZADOR
# ═══════════════════════════════════════════════════

@router.get("/me", response_model=UserWalletResponse)
async def get_my_wallet(current_user_id: str = Depends(get_current_user_id)):
    """Retorna a carteira do utilizador autenticado (cria se não existir)."""
    return await user_wallet_service.get_or_create(current_user_id)


@router.get("/me/transactions", response_model=List[TransactionResponse])
async def get_my_transactions(
    skip: int = 0,
    limit: int = 50,
    current_user_id: str = Depends(get_current_user_id),
):
    """Histórico paginado de transações da carteira do utilizador."""
    wallet = await user_wallet_service.get_or_create(current_user_id)
    return await user_wallet_service.get_transactions(str(wallet.id), skip=skip, limit=limit)


@router.get("/me/topups", response_model=List[TopUpResponse])
async def get_my_topups(current_user_id: str = Depends(get_current_user_id)):
    """Lista todos os pedidos de carregamento do utilizador."""
    return await user_wallet_service.list_user_topups(current_user_id)


# ── Top-Up: EMIS ────────────────────────────────────────────────────────
@router.post("/me/topup/emis", response_model=TopUpResponse, status_code=201)
async def request_emis_topup(
    data: TopUpCreate,
    current_user_id: str = Depends(get_current_user_id),
):
    """
    Inicia um carregamento via EMIS Angola.

    Retorna a **referência EMIS** que o utilizador usa para pagar no ATM/App bancária.
    O saldo é creditado **automaticamente** quando a EMIS confirma o pagamento via callback.
    """
    if data.metodo != "emis":
        raise HTTPException(status_code=400, detail="Use este endpoint apenas para pagamentos EMIS.")
    return await user_wallet_service.create_emis_topup(current_user_id, data.valor)


# ── Top-Up: Comprovativo Bancário ────────────────────────────────────────

@router.post("/me/topup/bank-transfer", response_model=TopUpResponse, status_code=201)
async def request_bank_transfer_topup(
    data: TopUpCreate,
    current_user_id: str = Depends(get_current_user_id),
):
    """
    Submete um pedido de carregamento via transferência bancária.

    Depois chame `POST /wallets/me/topup/{id}/comprovativo` para enviar o ficheiro.
    Um manager irá verificar e aprovar o pedido.
    """
    if data.metodo != "bank_transfer":
        raise HTTPException(status_code=400, detail="Use este endpoint apenas para transferência bancária.")
    return await user_wallet_service.create_bank_transfer_topup(
        current_user_id, data.valor, data.referencia
    )


@router.post("/me/topup/{topup_id}/comprovativo", response_model=TopUpResponse)
async def upload_comprovativo(
    topup_id: str,
    file: UploadFile = File(..., description="Ficheiro do comprovativo bancário (imagem ou PDF)"),
    current_user_id: str = Depends(get_current_user_id),
):
    """
    Faz upload do comprovativo bancário para um pedido de carregamento existente.

    - Aceita: imagens (JPEG, PNG) e PDF
    - O pedido fica em estado **pending** até um manager aprovar
    """
    allowed_types = ["image/jpeg", "image/png", "image/jpg", "application/pdf"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Tipo de ficheiro não suportado: {file.content_type}. Envie JPEG, PNG ou PDF."
        )

    content = await file.read()
    filename = f"comprovativo/{topup_id}/{uuid.uuid4()}_{file.filename}"
    url = await storage_service.upload_file(content, filename, file.content_type)

    if not url:
        raise HTTPException(status_code=500, detail="Erro ao fazer upload do comprovativo.")

    return await user_wallet_service.upload_comprovativo(topup_id, current_user_id, url)


# ═══════════════════════════════════════════════════
# CALLBACK EMIS — chamado pela EMIS Angola (sem auth de utilizador)
# ═══════════════════════════════════════════════════

@router.post("/emis/callback", include_in_schema=True)
async def emis_payment_callback(
    referencia: str,
    valor: float,
    x_emis_secret: Optional[str] = Header(None, alias="X-EMIS-Secret"),
):
    """
    **Webhook da EMIS Angola.**

    Chamado automaticamente pela EMIS quando um pagamento é confirmado.
    - Credita o saldo imediatamente na carteira do utilizador.
    - Envia email de confirmação ao utilizador.

    Protegido pelo header `X-EMIS-Secret` (configurar em `.env` → `EMIS_WEBHOOK_SECRET`).
    """
    from core.config import settings
    emis_secret = getattr(settings, "EMIS_WEBHOOK_SECRET", None)
    if emis_secret and x_emis_secret != emis_secret:
        raise HTTPException(status_code=403, detail="Acesso não autorizado ao callback EMIS.")

    req = await user_wallet_service.confirm_emis_payment(referencia, valor)
    return {
        "status": "success",
        "message": f"Pagamento EMIS confirmado. Saldo de {req.valor} AOA creditado.",
        "topup_id": str(req.id),
    }


# ═══════════════════════════════════════════════════
# CARTEIRA DA BANCADA
# ═══════════════════════════════════════════════════

@router.get("/bancada/{bancada_id}", response_model=BancadaWalletResponse)
async def get_bancada_wallet(
    bancada_id: str,
    current_user_id: str = Depends(get_current_user_id),
):
    """Retorna a carteira da bancada. Apenas OWNER ou ADMIN podem consultar."""
    role = await bancada_service.get_user_role(bancada_id, current_user_id)
    if role not in ["OWNER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Sem permissão para consultar esta carteira.")
    return await bancada_wallet_service.get_or_create(bancada_id)


@router.get("/bancada/{bancada_id}/transactions", response_model=List[TransactionResponse])
async def get_bancada_transactions(
    bancada_id: str,
    skip: int = 0,
    limit: int = 50,
    current_user_id: str = Depends(get_current_user_id),
):
    """Histórico paginado de transações da bancada. Apenas OWNER ou ADMIN."""
    role = await bancada_service.get_user_role(bancada_id, current_user_id)
    if role not in ["OWNER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Sem permissão.")
    return await bancada_wallet_service.get_transactions(bancada_id, skip=skip, limit=limit)


# ═══════════════════════════════════════════════════
# PAINEL DE MANAGERS — aprovação de carregamentos
# ═══════════════════════════════════════════════════

@router.get("/admin/topups", response_model=List[TopUpResponse])
async def list_pending_topups():
    """Lista todos os pedidos de carregamento **pendentes** (Acesso livre temporário)."""
    return await user_wallet_service.list_pending_topups()


@router.post("/admin/topups/{topup_id}/approve", response_model=TopUpResponse)
async def approve_topup(
    topup_id: str,
    data: TopUpApproveRequest,
):
    """
    Aprova um pedido de carregamento por comprovativo bancário (Acesso livre temporário).
    """
    return await user_wallet_service.approve_topup(
        topup_id, "manual_admin", data.notas_admin
    )


@router.post("/admin/topups/{topup_id}/reject", response_model=TopUpResponse)
async def reject_topup(
    topup_id: str,
    data: TopUpRejectRequest,
):
    """Rejeita um pedido de carregamento (Acesso livre temporário)."""
    return await user_wallet_service.reject_topup(
        topup_id, "manual_admin", data.notas_admin
    )


# ═══════════════════════════════════════════════════
# MÉTODOS DE LEVANTAMENTO (COORDENADAS BANCÁRIAS)
# ═══════════════════════════════════════════════════

@router.get(
    "/bancada/{bancada_id}/withdrawal-methods",
    summary="Listar métodos de levantamento",
    tags=["withdrawal"],
)
async def list_withdrawal_methods(
    bancada_id: str,
    current_user_id: str = Depends(get_current_user_id),
):
    """Retorna todos os métodos de levantamento (contas bancárias) da bancada."""
    role = await bancada_service.get_user_role(bancada_id, current_user_id)
    if role not in ["OWNER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Sem permissão.")

    from modules.bancadas.model import WithdrawalMethod
    from modules.bancadas.schema import WithdrawalMethodResponse
    methods = await WithdrawalMethod.find({"bancada_id": bancada_id, "is_active": True}).all()
    return methods


@router.post(
    "/bancada/{bancada_id}/withdrawal-methods",
    status_code=201,
    summary="Adicionar método de levantamento",
    tags=["withdrawal"],
)
async def create_withdrawal_method(
    bancada_id: str,
    data: dict,
    current_user_id: str = Depends(get_current_user_id),
):
    """
    Adiciona uma nova conta bancária como método de levantamento da bancada.

    Campos obrigatórios: `bank_name`, `account_number`, `iban`, `holder_name`.
    """
    role = await bancada_service.get_user_role(bancada_id, current_user_id)
    if role not in ["OWNER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Sem permissão.")

    from modules.bancadas.model import WithdrawalMethod
    from datetime import datetime
    method = WithdrawalMethod(
        bancada_id=bancada_id,
        bank_name=data.get("bank_name"),
        account_number=data.get("account_number"),
        iban=data.get("iban"),
        holder_name=data.get("holder_name"),
        is_active=True,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    await method.save()
    return method


@router.delete(
    "/bancada/{bancada_id}/withdrawal-methods/{method_id}",
    status_code=204,
    summary="Remover método de levantamento",
    tags=["withdrawal"],
)
async def delete_withdrawal_method(
    bancada_id: str,
    method_id: str,
    current_user_id: str = Depends(get_current_user_id),
):
    """Desativa (soft delete) um método de levantamento da bancada."""
    role = await bancada_service.get_user_role(bancada_id, current_user_id)
    if role not in ["OWNER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Sem permissão.")

    from modules.bancadas.model import WithdrawalMethod
    method = await WithdrawalMethod.find({"id": method_id, "bancada_id": bancada_id}).first()
    if not method:
        raise HTTPException(status_code=404, detail="Método não encontrado.")
    method.is_active = False
    await method.save()


# ═══════════════════════════════════════════════════
# PEDIDOS DE LEVANTAMENTO (SAQUES)
# ═══════════════════════════════════════════════════

@router.post(
    "/bancada/{bancada_id}/withdrawals",
    status_code=201,
    summary="Solicitar levantamento",
    tags=["withdrawal"],
)
async def request_withdrawal(
    bancada_id: str,
    method_id: str,
    amount: float,
    current_user_id: str = Depends(get_current_user_id),
):
    """
    Cria um pedido de levantamento de saldo da carteira da bancada.

    - Valida saldo disponível
    - Verifica que o método pertence à bancada
    - Cria o pedido com estado **pending**
    """
    role = await bancada_service.get_user_role(bancada_id, current_user_id)
    if role not in ["OWNER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Sem permissão.")
    return await bancada_wallet_service.create_withdrawal_request(bancada_id, method_id, amount)


@router.get(
    "/bancada/{bancada_id}/withdrawals",
    summary="Histórico de levantamentos",
    tags=["withdrawal"],
)
async def list_withdrawals(
    bancada_id: str,
    current_user_id: str = Depends(get_current_user_id),
):
    """Lista todos os pedidos de levantamento da bancada com o método populado."""
    role = await bancada_service.get_user_role(bancada_id, current_user_id)
    if role not in ["OWNER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Sem permissão.")
    return await bancada_wallet_service.list_withdrawals(bancada_id)


@router.patch(
    "/admin/withdrawals/{request_id}",
    summary="Processar levantamento (admin)",
    tags=["withdrawal"],
)
async def process_withdrawal(
    request_id: str,
    status: str,
    notes: Optional[str] = None,
):
    """
    Atualiza o estado de um pedido de levantamento.

    **Status válidos:** `approved` → `done` → (ou) `rejected`

    Apenas o estado `done` efetua o débito real no saldo.
    """
    valid = ["approved", "done", "rejected"]
    if status not in valid:
        raise HTTPException(status_code=400, detail=f"Estado inválido. Use: {valid}")
    return await bancada_wallet_service.process_withdrawal(request_id, "admin", status, notes)
