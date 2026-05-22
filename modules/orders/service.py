from fastapi import HTTPException
from .model import Order, Delivery
from modules.wallets.model import UserWallet, BancadaWallet, Transaction
from modules.products.service import product_service
from modules.notifications.service import notification_service
from modules.bancadas.service import bancada_service
from datetime import datetime
from typing import List, Optional

class OrderService:
    PLATFORM_FEE = 0.05 # 5% Fixa como default
    
    async def create_order(self, user_id: str, cart_items: list, total: float, address_id: str) -> Order:
        """
        Cria o pedido registrando o snapshot dos preços e bancadas.
        """
        items_detail = []
        for item in cart_items:
            product = await product_service.get_by_id(item["produtoId"])
            if product:
                bancada_id = product.bancada_id.id if hasattr(product.bancada_id, "id") else product.bancada_id
                
                items_detail.append({
                    "produtoId": item["produtoId"],
                    "quantidade": item["quantidade"],
                    "preco_unitario": product.preco,
                    "bancada_id": str(bancada_id),
                    "is_affiliate": product.parent_id is not None,
                    "original_owner_bancada": product.bancada_owner_id if product.parent_id else None,
                    "affiliate_commission": product.percentagem_afiliacao if product.parent_id else 0.0
                })
        
        order = Order(
            user_id=user_id, 
            total=total, 
            items=items_detail, 
            status="pending",
            address_id=address_id
        )
        await order.save()
        return order

    async def process_payment(self, order_id: str) -> bool:
        """
        Apenas valida se o usuário tem saldo para o pedido (pré-verificação).
        O débito real ocorrerá na entrega.
        """
        order = await Order.find({"id": order_id}).first()
        if not order: return False
        
        user_wallet = await UserWallet.find({"user_id": order.user_id}).first()
        if not user_wallet or user_wallet.saldo < order.total:
            return False
            
        order.status = "processing" # Pedido aceito, aguardando entrega
        await order.save()
        return True

    async def finalize_order_payment(self, order_id: str) -> bool:
        """
        Efetua o pagamento real, retira da carteira do user e distribui lucros.
        Chamado quando a entrega é concluída.
        """
        order = await Order.find({"id": order_id}).first()
        if not order or order.status == "paid":
            return False

        user_wallet = await UserWallet.find({"user_id": order.user_id}).first()
        if not user_wallet or user_wallet.saldo < order.total:
            return False

        # 1. Débito do Usuário
        saldo_antes = user_wallet.saldo
        user_wallet.saldo -= order.total
        await user_wallet.save()

        await Transaction(
            tipo="debit", origem="user", wallet_id=str(user_wallet.id),
            valor=order.total, saldo_antes=saldo_antes, saldo_depois=user_wallet.saldo,
            descricao=f"Pagamento finalizado na entrega - Pedido #{order_id}",
            referencia_id=order_id
        ).save()

        # 2. Distribuição de Lucros (Owner + Afiliados) e Taxas de Entrega
        for item in order.items:
            subtotal = item["preco_unitario"] * item["quantidade"]
            platform_fee = subtotal * self.PLATFORM_FEE
            net_amount = subtotal - platform_fee

            if item.get("is_affiliate") and item.get("original_owner_bancada"):
                affiliate_share = net_amount * (item["affiliate_commission"] / 100)
                owner_share = net_amount - affiliate_share
                
                await self._credit_bancada(item["bancada_id"], affiliate_share, order_id, "Lucro Afiliado")
                await self._credit_bancada(item["original_owner_bancada"], owner_share, order_id, "Venda via Afiliado")
            else:
                await self._credit_bancada(item["bancada_id"], net_amount, order_id, "Venda Direta")

        # 3. Pagar Entregadores
        deliveries = await Delivery.find({"order_id": order_id}).all()
        for delivery in deliveries:
            if delivery.delivery_person_id and delivery.delivery_fee > 0:
                await self._credit_courier(delivery.delivery_person_id, delivery.delivery_fee, order_id)

        order.status = "paid"
        await order.save()
        return True

    async def _credit_courier(self, user_id: str, amount: float, order_id: str):
        """Credita o valor da entrega na carteira do entregador (Bancada ou User)."""
        # Tenta encontrar uma carteira de bancada onde o entregador é o OWNER
        from modules.bancadas.model import Bancada
        bancada = await Bancada.find({"owner_id": user_id}).first()
        
        if bancada:
            # Se ele tem uma bancada, cai na BancadaWallet
            await self._credit_bancada(str(bancada.id), amount, order_id, "Taxa de Entrega")
        else:
            # Se não, cai na UserWallet pessoal
            wallet = await UserWallet.find({"user_id": user_id}).first()
            if wallet:
                antes = wallet.saldo
                wallet.saldo += amount
                await wallet.save()
                await Transaction(
                    tipo="credit", origem="system", wallet_id=str(wallet.id),
                    valor=amount, saldo_antes=antes, saldo_depois=wallet.saldo,
                    descricao=f"Taxa de Entrega - Pedido #{order_id}", referencia_id=order_id
                ).save()

    async def complete_delivery(self, delivery_id: str):
        """Marca uma entrega como concluída e processa o pagamento final do pedido."""
        delivery = await Delivery.find({"id": delivery_id}).first()
        if delivery:
            delivery.status = "delivered"
            await delivery.save()
            
            # Se for a última entrega do pedido, processa o pagamento
            all_deliveries = await Delivery.find({"order_id": delivery.order_id}).all()
            if all(d.status == "delivered" for d in all_deliveries):
                await self.finalize_order_payment(str(delivery.order_id))
            return True
        return False

    async def _credit_bancada(self, bancada_id: str, amount: float, order_id: str, desc: str):
        wallet = await BancadaWallet.find({"bancada_id": bancada_id}).first()
        if wallet:
            antes = wallet.saldo
            wallet.saldo += amount
            await wallet.save()
            await Transaction(
                tipo="sale", origem="bancada", wallet_id=str(wallet.id),
                valor=amount, saldo_antes=antes, saldo_depois=wallet.saldo,
                descricao=f"{desc} - Pedido #{order_id}", referencia_id=order_id
            ).save()

    async def update_delivery_location(self, delivery_id: str, lat: float, lng: float):
        """Atualiza a posição GPS do entregador em tempo real."""
        delivery = await Delivery.find({"id": delivery_id}).first()
        if delivery:
            delivery.current_lat = lat
            delivery.current_lng = lng
            delivery.last_location_update = datetime.now()
            await delivery.save()
            return True
        return False

    async def assign_delivery_person(self, delivery_id: str, delivery_person_id: str, bancada_id: str, fee: float = 0.0) -> Optional[Delivery]:
        """
        Atribui um entregador a uma entrega de uma bancada com taxa definida.
        """
        delivery = await Delivery.find({"id": delivery_id, "bancada_id": bancada_id}).first()
        if not delivery:
            return None

        delivery.delivery_person_id = delivery_person_id
        delivery.delivery_fee = fee
        delivery.status = "pending" # Aguardando coleta
        await delivery.save()
        return delivery

    async def pickup_delivery(self, delivery_id: str, user_id: str) -> bool:
        """Marca a entrega como coletada pelo entregador."""
        delivery = await Delivery.find({"id": delivery_id, "delivery_person_id": user_id}).first()
        if delivery:
            delivery.status = "picked_up"
            await delivery.save()
            return True
        return False

order_service = OrderService()
