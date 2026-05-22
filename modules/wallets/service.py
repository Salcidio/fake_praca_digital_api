import random
import string
from datetime import datetime, timedelta, timezone
from typing import Optional, List
from uuid import uuid4
from fastapi import HTTPException
from .model import UserWallet, BancadaWallet, TopUpRequest, Transaction, WithdrawalRequest
from modules.bancadas.model import WithdrawalMethod


# ─────────────────── helpers ────────────────────

def _generate_emis_ref() -> str:
    """Gera uma referência EMIS de 9 dígitos aleatória."""
    return "".join(random.choices(string.digits, k=9))

def _generate_card_number() -> str:
    """Gera um número de cartão de 16 dígitos aleatório e único."""
    return "".join(random.choices(string.digits, k=16))


def _build_payment_info(payment_key: str, phone: str, internal_tx_id: str) -> dict:
    """
    Constrói o paymentInfo correto com base no prefixo da payment_key. 
    - GPO* → cobrança direta via número de telemóvel (phoneNumber)
    - REF* → pagamento por referência com data limite de 1 dia (referenceNumber + dueDate)
    """
    prefix = payment_key

    if prefix.startswith("GPO"):
        # Normalizar o número: garantir entre 9-15 chars conforme a API AppyPay
        phone_normalized = phone.strip().replace(" ", "").replace("+", "")
        return {"phoneNumber": phone_normalized}

    if prefix.startswith("REF"):
        # Referência numérica de 9 dígitos + expiração de 1 dia
        reference_number = _generate_emis_ref()
        due_date = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S")
        return {
            "referenceNumber": reference_number,
            "dueDate": due_date,
        }

    # Fallback genérico para outros tipos de payment_key
    return {}


async def _record_transaction(
    wallet_id: str,
    origem: str,
    tipo: str,
    valor: float,
    saldo_antes: float,
    saldo_depois: float,
    descricao: str,
    referencia_id: Optional[str] = None,
) -> Transaction:
    tx = Transaction(
        tipo=tipo,
        origem=origem,
        wallet_id=wallet_id,
        valor=valor,
        saldo_antes=saldo_antes,
        saldo_depois=saldo_depois,
        descricao=descricao,
        referencia_id=referencia_id,
        created_at=datetime.utcnow(),
    )
    await tx.save()
    return tx


# ─────────────────── UserWallet ────────────────────

class UserWalletService:

    @staticmethod
    async def get_or_create(user_id: str) -> UserWallet:
        """Retorna a carteira do utilizador ou cria uma nova."""
        wallet = await UserWallet.find({"user_id": user_id}).first()
        if not wallet:
            wallet = UserWallet(
                user_id=user_id,
                saldo=0.0,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
            await wallet.save()
        return wallet

    @staticmethod
    async def get_transactions(wallet_id: str, skip: int = 0, limit: int = 50) -> List[Transaction]:
        """Histórico paginado de transações da carteira."""
        txs = await Transaction.find({"wallet_id": wallet_id}).all()
        txs.sort(key=lambda t: t.created_at or datetime.min, reverse=True)
        return txs[skip: skip + limit]

    # ── Top-Up: EMIS ──────────────────────────────────────────────────────

    @staticmethod
    async def create_emis_topup(user_id: str, valor: float) -> TopUpRequest:
        """
        Cria um pedido de carregamento EMIS.
        Gera uma referência que o utilizador usa para pagar no ATM/EMIS.
        O saldo é creditado automaticamente quando o callback EMIS chega.
        """
        wallet = await UserWalletService.get_or_create(user_id)
        emis_ref = _generate_emis_ref()

        req = TopUpRequest(
            user_id=user_id,
            wallet_id=str(wallet.id),
            metodo="emis",
            valor=valor,
            emis_referencia=emis_ref,
            status="pending",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        await req.save()
        return req

    @staticmethod
    async def confirm_emis_payment(emis_referencia: str, valor_pago: float) -> TopUpRequest:
        """
        Chamado pelo callback da EMIS quando o pagamento é confirmado.
        Credita o saldo automaticamente.
        """
        req = await TopUpRequest.find({
            "emis_referencia": emis_referencia,
            "status": "pending",
        }).first()

        if not req:
            raise HTTPException(
                status_code=404,
                detail=f"Pedido EMIS com referência {emis_referencia} não encontrado ou já processado."
            )

        if abs(req.valor - valor_pago) > 0.01:
            raise HTTPException(
                status_code=400,
                detail=f"Valor pago ({valor_pago} AOA) não corresponde ao pedido ({req.valor} AOA)."
            )

        wallet = await UserWallet.find({"id": req.wallet_id}).first()
        if not wallet:
            raise HTTPException(status_code=404, detail="Carteira não encontrada.")

        saldo_antes = wallet.saldo
        wallet.saldo += req.valor
        wallet.updated_at = datetime.utcnow()
        await wallet.save()

        req.status = "approved"
        req.updated_at = datetime.utcnow()
        await req.save()

        await _record_transaction(
            wallet_id=str(wallet.id),
            origem="user",
            tipo="credit",
            valor=req.valor,
            saldo_antes=saldo_antes,
            saldo_depois=wallet.saldo,
            descricao=f"Carregamento via EMIS (ref: {emis_referencia})",
            referencia_id=str(req.id),
        )

        # Notificação in-app
        try:
            from modules.notifications.service import notification_service
            await notification_service.create_notification({
                "user_id": req.user_id,
                "titulo": "✅ Saldo Creditado!",
                "descricao": f"O seu carregamento de {req.valor} AOA via EMIS foi processado com sucesso.",
                "type": "topup_success",
                "payload": {"topup_id": str(req.id), "metodo": "emis"}
            })
        except Exception as e:
            print(f"[WALLET]  Notificação EMIS falhou: {e}")

        return req

    # ── Top-Up: AppyPay ───────────────────────────────────────────────────

    @staticmethod
    async def create_appypay_topup(user_id: str, valor: float, payment_method: str) -> TopUpRequest:
        """
        Cria um pedido de carregamento via AppyPay.
        """
        from integrations.appypay.client import appypay_client
        from modules.users.service import user_service
        from .model import PaymentMethod
        
        # Validar se o método de pagamento existe e está ativo
        method = await PaymentMethod.find({"payment_key": payment_method, "is_active": True}).first()
        if not method:
            raise HTTPException(
                status_code=400, 
                detail=f"Método de pagamento '{payment_method}' não disponível ou inexistente."
            )

        wallet = await UserWalletService.get_or_create(user_id)
        user = await user_service.get_by_id(user_id)
        # Gerar ID de transação: máx 15 chars alfanuméricos (requisito AppyPay)
        internal_tx_id = uuid4().hex[:15]
        
        # Construir o paymentInfo dinamicamente com base no prefixo da payment_key
        payment_info = _build_payment_info(
            payment_key=payment_method,
            phone=user.phone if user else "900000000",
            internal_tx_id=internal_tx_id,
        )

        # Preparar dados para AppyPay
        appypay_data = {
            "amount": valor,
            "currency": "AOA",
            "description": f"Carregamento de Carteira Praca Digital",
            "merchantTransactionId": internal_tx_id,
            "paymentMethod": payment_method,
            "paymentInfo": payment_info,
            "notify": {
                "name": user.full_name if user else "Cliente",
                "telephone": user.phone if user else "900000000",
                "email": user.email if user else "cliente@email.com",
                "smsNotification": True,
                "emailNotification": True 
            }
        }

        # Para referências (REF), guardar o referenceNumber para rastreamento
        emis_ref = payment_info.get("referenceNumber") if payment_method.upper().startswith("REF") else None

        # Criar e salvar o TopUpRequest antes de chamar a AppyPay para evitar race conditions
        req = TopUpRequest(
            user_id=user_id,
            wallet_id=str(wallet.id),
            metodo="appypay",
            valor=valor,
            referencia=internal_tx_id,
            emis_referencia=emis_ref,
            appypay_id=None,
            status="pending",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        await req.save()

        try:
            response = await appypay_client.create_charge(appypay_data)
            appypay_id = response.get("id") or response.get("chargeId")
            
            # Atualizar o ID da cobrança recebida
            req.appypay_id = appypay_id
            req.updated_at = datetime.utcnow()
            await req.save()
        except Exception as e:
            print(f"[WALLET] Falha ao criar cobrança AppyPay: {e}")
            # Em caso de falha na chamada, marcar o pedido como rejeitado para não ficar pendente
            req.status = "rejected"
            req.notas_admin = f"Falha na criação da cobrança: {str(e)}"
            req.updated_at = datetime.utcnow()
            await req.save()
            raise HTTPException(status_code=500, detail="Falha ao processar pagamento com AppyPay.")

        return req

    @staticmethod
    async def confirm_appypay_payment(merchant_tx_id: str, status: str) -> TopUpRequest:
        """
        Processa a confirmação de pagamento vinda do webhook da AppyPay.
        """
        import traceback
        print(f"[DIAGNÓSTICO] confirm_appypay_payment chamado para txId: {merchant_tx_id} com status: {status}")
        print("[DIAGNÓSTICO] Origem da chamada:")
        traceback.print_stack()

        req = await TopUpRequest.find({
            "referencia": merchant_tx_id,
            "metodo": "appypay",
            "status": "pending",
        }).first()

        if not req:
            raise HTTPException(
                status_code=404,
                detail=f"Pedido AppyPay com referência {merchant_tx_id} não encontrado ou já processado."
            )

        if status.lower() not in ["success", "completed", "paid", "approved"]:
            req.status = "rejected"
            req.appypay_status = status
            req.updated_at = datetime.utcnow()
            await req.save()
            return req

        wallet = await UserWallet.find({"id": req.wallet_id}).first()
        if not wallet:
            raise HTTPException(status_code=404, detail="Carteira não encontrada.")

        saldo_antes = wallet.saldo
        wallet.saldo += req.valor
        wallet.updated_at = datetime.utcnow()
        await wallet.save()

        req.status = "approved"
        req.appypay_status = status
        req.updated_at = datetime.utcnow()
        await req.save()

        await _record_transaction(
            wallet_id=str(wallet.id),
            origem="user",
            tipo="credit",
            valor=req.valor,
            saldo_antes=saldo_antes,
            saldo_depois=wallet.saldo,
            descricao=f"Carregamento via AppyPay (Ref: {merchant_tx_id})",
            referencia_id=str(req.id),
        )

        # Notificação in-app
        try:
            from modules.notifications.service import notification_service
            await notification_service.create_notification({
                "user_id": req.user_id,
                "titulo": "Saldo Creditado (AppyPay)!",
                "descricao": f"O seu carregamento de {req.valor} AOA via AppyPay foi processado com sucesso.",
                "type": "topup_success",
                "payload": {"topup_id": str(req.id), "metodo": "appypay"}
            })
        except Exception as e:
            print(f"[WALLET]  Notificação AppyPay falhou: {e}")

        return req

    # ── Top-Up: Comprovativo Bancário ─────────────────────────────────────

    @staticmethod
    async def create_bank_transfer_topup(user_id: str, valor: float, referencia: Optional[str] = None) -> TopUpRequest:
        """
        Cria um pedido de carregamento via comprovativo bancário.
        O utilizador depois fará upload do comprovativo.
        Requer aprovação manual de um manager.
        """
        wallet = await UserWalletService.get_or_create(user_id)

        req = TopUpRequest(
            user_id=user_id,
            wallet_id=str(wallet.id),
            metodo="bank_transfer",
            valor=valor,
            referencia=referencia,
            status="pending",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        await req.save()

        return req

    @staticmethod
    async def upload_comprovativo(request_id: str, user_id: str, url: str) -> TopUpRequest:
        """Anexa o URL do comprovativo ao pedido de carregamento."""
        req = await TopUpRequest.find({"id": request_id, "user_id": user_id}).first()
        if not req:
            raise HTTPException(status_code=404, detail="Pedido não encontrado.")
        if req.status != "pending":
            raise HTTPException(status_code=400, detail="Este pedido já foi processado.")

        req.comprovativo_url = url
        req.updated_at = datetime.utcnow()
        await req.save()
        return req

    # ── Aprovação / Rejeição (managers) ──────────────────────────────────

    @staticmethod
    async def approve_topup(request_id: str, manager_id: str, notas: Optional[str] = None) -> TopUpRequest:
        """Manager aprova o pedido de carregamento e credita o saldo."""
        req = await TopUpRequest.find({"id": request_id}).first()
        if not req:
            raise HTTPException(status_code=404, detail="Pedido não encontrado.")
        if req.status != "pending":
            raise HTTPException(status_code=400, detail=f"Pedido já está {req.status}.")
        
        wallet = await UserWallet.find({"id": req.wallet_id}).first()
        if not wallet:
            raise HTTPException(status_code=404, detail="Carteira não encontrada.")

        saldo_antes = wallet.saldo
        wallet.saldo += req.valor
        wallet.updated_at = datetime.utcnow()
        await wallet.save()

        req.status = "approved"
        req.aprovado_por = manager_id
        req.notas_admin = notas
        req.updated_at = datetime.utcnow()
        await req.save()

        await _record_transaction(
            wallet_id=str(wallet.id),
            origem="user",
            tipo="credit",
            valor=req.valor,
            saldo_antes=saldo_antes,
            saldo_depois=wallet.saldo,
            descricao=f"Carregamento via comprovativo bancário aprovado",
            referencia_id=str(req.id),
        )

        # Notificar o utilizador
        from modules.notifications.service import notification_service
        await notification_service.create_notification({
            "user_id": req.user_id,
            "titulo": "✅ Carregamento Aprovado!",
            "descricao": f"O seu pedido de carregamento de {req.valor} AOA foi aprovado. O saldo já está disponível.",
            "type": "topup_approved",
            "payload": {"topup_id": str(req.id), "metodo": "bank_transfer"}
        })

        return req

    @staticmethod
    async def reject_topup(request_id: str, manager_id: str, notas: str) -> TopUpRequest:
        """Manager rejeita o pedido de carregamento."""
        req = await TopUpRequest.find({"id": request_id}).first()
        if not req:
            raise HTTPException(status_code=404, detail="Pedido não encontrado.")
        if req.status != "pending":
            raise HTTPException(status_code=400, detail=f"Pedido já está {req.status}.")

        req.status = "rejected"
        req.aprovado_por = manager_id
        req.notas_admin = notas
        req.updated_at = datetime.utcnow()
        await req.save()

        # Notificar o utilizador
        from modules.notifications.service import notification_service
        await notification_service.create_notification({
            "user_id": req.user_id,
            "titulo": "❌ Carregamento Rejeitado",
            "descricao": f"O seu pedido de carregamento de {req.valor} AOA foi rejeitado. Motivo: {notas}",
            "type": "topup_rejected",
            "payload": {"topup_id": str(req.id), "metodo": "bank_transfer", "motivo": notas}
        })

        return req


# ─────────────────── BancadaWallet ────────────────────

class BancadaWalletService:

    @staticmethod
    async def get_or_create(bancada_id: str) -> BancadaWallet:
        """Retorna a carteira da bancada ou cria uma nova com ID de 16 dígitos."""
        wallet = await BancadaWallet.find({"bancada_id": bancada_id}).first()
        if not wallet:
            card_number = _generate_card_number()
            while await BancadaWallet.find({"card_number": card_number}).first():
                card_number = _generate_card_number()

            wallet = BancadaWallet(
                bancada_id=bancada_id,
                saldo=0.0,
                card_number=card_number,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
            await wallet.save()
        elif not wallet.card_number:
            card_number = _generate_card_number()
            while await BancadaWallet.find({"card_number": card_number}).first():
                card_number = _generate_card_number()
            wallet.card_number = card_number
            await wallet.save()
            
        return wallet

    @staticmethod
    async def get_transactions(bancada_id: str, skip: int = 0, limit: int = 50) -> List[Transaction]:
        """Histórico paginado de transações da carteira da bancada."""
        wallet = await BancadaWalletService.get_or_create(bancada_id)
        txs = await Transaction.find({"wallet_id": str(wallet.id)}).all()
        txs.sort(key=lambda t: t.created_at or datetime.min, reverse=True)
        return txs[skip: skip + limit]

    @staticmethod
    async def credit_sale(bancada_id: str, valor: float, descricao: str, referencia_id: Optional[str] = None) -> BancadaWallet:
        wallet = await BancadaWalletService.get_or_create(bancada_id)
        saldo_antes = wallet.saldo
        wallet.saldo += valor
        wallet.updated_at = datetime.utcnow()
        await wallet.save()

        await _record_transaction(
            wallet_id=str(wallet.id),
            origem="bancada",
            tipo="sale",
            valor=valor,
            saldo_antes=saldo_antes,
            saldo_depois=wallet.saldo,
            descricao=descricao,
            referencia_id=referencia_id,
        )
        return wallet

    @staticmethod
    async def create_withdrawal_request(bancada_id: str, method_id: str, amount: float) -> WithdrawalRequest:
        wallet = await BancadaWalletService.get_or_create(bancada_id)
        if wallet.saldo < amount:
            raise HTTPException(status_code=400, detail="Saldo insuficiente.")
        
        method = await WithdrawalMethod.find({"id": method_id, "bancada_id": bancada_id}).first()
        if not method:
            raise HTTPException(status_code=404, detail="Método não encontrado.")

        req = WithdrawalRequest(
            bancada_id=bancada_id,
            wallet_id=str(wallet.id),
            method_id=method_id,
            amount=amount,
            status="pending",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        await req.save()
        return req

    @staticmethod
    async def list_withdrawals(bancada_id: str) -> List[WithdrawalRequest]:
        return await WithdrawalRequest.find({"bancada_id": bancada_id}).populate("method_id").all()

    @staticmethod
    async def process_withdrawal(request_id: str, admin_id: str, status: str, notes: Optional[str] = None) -> WithdrawalRequest:
        req = await WithdrawalRequest.find({"id": request_id}).populate("method_id").first()
        if not req:
            raise HTTPException(status_code=404, detail="Pedido não encontrado.")
        
        wallet = await BancadaWallet.find({"id": req.wallet_id}).first()
        if status == "done" and req.status != "done":
            if wallet.saldo < req.amount:
                 raise HTTPException(status_code=400, detail="Saldo insuficiente.")
            
            saldo_antes = wallet.saldo
            wallet.saldo -= req.amount
            await wallet.save()
            await _record_transaction(str(wallet.id), "bancada", "debit", req.amount, saldo_antes, wallet.saldo, f"Levantamento concluído", request_id)
        
        req.status = status
        req.processed_at = datetime.utcnow()
        req.processed_by = admin_id
        req.notes = notes
        await req.save()

        # Notificar o dono da bancada
        try:
            from modules.bancadas.service import bancada_service
            from modules.notifications.service import notification_service
            bancada = await bancada_service.get_by_id(req.bancada_id)
            if bancada:
                status_pt = {
                    "approved": "Aprovado",
                    "done": "Concluído",
                    "rejected": "Rejeitado"
                }.get(status, status)

                await notification_service.create_notification({
                    "user_id": bancada.owner_id,
                    "titulo": f"💸 Levantamento {status_pt}",
                    "descricao": f"O seu pedido de levantamento de {req.amount} AOA da bancada '{bancada.name}' foi marcado como {status_pt}.",
                    "type": "withdrawal_update",
                    "payload": {"request_id": str(req.id), "status": status, "bancada_name": bancada.name}
                })
        except Exception as e:
            print(f"[WALLET]  Notificação de levantamento falhou: {e}")

        return req

user_wallet_service = UserWalletService()
bancada_wallet_service = BancadaWalletService()
