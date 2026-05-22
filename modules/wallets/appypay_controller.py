import asyncio
from fastapi import APIRouter, HTTPException, Depends, Request
from .service import user_wallet_service
from api.v1.deps import get_current_user_id
from pydantic import BaseModel
from typing import Optional

router = APIRouter()

class AppyPayTopUpCreate(BaseModel):
    valor: float
    payment_method: str # payment_key do PaymentMethod

@router.post("/topup")
async def create_appypay_topup(
    data: AppyPayTopUpCreate,
    user_id: str = Depends(get_current_user_id)
):
    """
    Inicia um processo de carregamento via AppyPay.
    """
    return await user_wallet_service.create_appypay_topup(user_id, data.valor, data.payment_method)

@router.post("/webhook")
async def appypay_webhook(request: Request):
    """
    Recebe notificações de pagamento da AppyPay.

    Estrutura esperada do payload:
    {
        "merchantTransactionId": "...",
        "responseStatus": {
            "successful": true,
            "status": "Success",
            "code": 100
        }
    }

    IMPORTANTE: Retorna sempre 200 para a AppyPay não reenviar.
    Usa retry interno para lidar com race condition (webhook pode
    chegar antes do TopUpRequest ser persistido).
    """
    payload = await request.json()
    print("\n" + "="*80)
    print("🚨 [APPYPAY WEBHOOK] NOTIFICAÇÃO RECEBIDA DO GATEWAY!")
    print(f"   Payload: {payload}")
    print("="*80 + "\n")

    merchant_tx_id = payload.get("merchantTransactionId")
    if not merchant_tx_id:
        # Retornar 200 mesmo assim — payload inválido não deve gerar reenvio
        print("❌ [APPYPAY WEBHOOK] merchantTransactionId em falta. Ignorando.")
        return {"received": True, "processed": False, "reason": "missing_tx_id"}

    response_status = payload.get("responseStatus", {})
    successful: bool = response_status.get("successful", False)
    status_code: int = response_status.get("code", 0)
    status_label: str = response_status.get("status", "")

    # AppyPay considera sucesso quando successful=true e code=100
    is_success = successful and status_code == 100
    status_final = "success" if is_success else status_label

    print(f"ℹ️ [APPYPAY WEBHOOK] Processando: txId={merchant_tx_id} | sucesso={is_success} | status={status_label} | code={status_code}")

    # Retry para lidar com race condition: o webhook pode chegar antes
    # de o TopUpRequest ser persistido na BD pela rota /topup.
    max_tentativas = 4
    delay_segundos = 2

    for tentativa in range(1, max_tentativas + 1):
        try:
            resultado = await user_wallet_service.confirm_appypay_payment(
                merchant_tx_id=merchant_tx_id,
                status=status_final,
            )
            print(f"[APPYPAY WEBHOOK] Processado com sucesso na tentativa {tentativa}.")
            return {"received": True, "processed": True}
        except HTTPException as e:
            if e.status_code == 404 and tentativa < max_tentativas:
                print(f"[APPYPAY WEBHOOK] TopUpRequest não encontrado (tentativa {tentativa}/{max_tentativas}). A aguardar {delay_segundos}s...")
                await asyncio.sleep(delay_segundos)
            else:
                # Já processado ou erro definitivo — retornar 200 na mesma
                print(f"[APPYPAY WEBHOOK] Não processado após {tentativa} tentativas: {e.detail}")
                return {"received": True, "processed": False, "reason": e.detail}
        except Exception as e:
            print(f"[APPYPAY WEBHOOK] Erro inesperado: {e}")
            return {"received": True, "processed": False, "reason": "internal_error"}

    return {"received": True, "processed": False, "reason": "topup_not_found_after_retries"}



# ─────────────────────────────── PAYMENT METHODS ───────────────────────
from .model import PaymentMethod
from .schema import PaymentMethodCreate, PaymentMethodResponse
from api.v1.deps import get_current_manager
from typing import List

@router.get("/payment-methods", response_model=List[PaymentMethodResponse])
async def list_payment_methods():
    """
    Lista todos os métodos de pagamento ativos.
    """
    return await PaymentMethod.find({"is_active": True}).all()

@router.post("/admin/payment-methods", response_model=PaymentMethodResponse, status_code=201)
async def create_payment_method(
    data: PaymentMethodCreate,
    manager: str = Depends(get_current_manager)
):
    """
    Cria um novo método de pagamento (Apenas Manager).
    """
    pm = PaymentMethod(**data.dict())
    await pm.save()
    return pm

@router.delete("/admin/payment-methods/{method_id}", status_code=204)
async def delete_payment_method(
    method_id: str,
    manager: str = Depends(get_current_manager)
):
    """
    Desativa um método de pagamento (Apenas Manager).
    """
    pm = await PaymentMethod.find({"id": method_id}).first()
    if not pm:
        raise HTTPException(status_code=404, detail="Método de pagamento não encontrado.")
    pm.is_active = False
    await pm.save()
    return None
