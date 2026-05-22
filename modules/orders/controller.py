from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from api.v1.deps import get_current_user_id
from .service import order_service
from modules.cart.service import cart_service
from typing import List

router = APIRouter()

@router.post("/checkout", summary="Finalizar Compra", description="Transforma o carrinho em um pedido, processa o pagamento via carteira e divide lucros entre donos de bancada e afiliados.")
async def checkout(data: dict, background_tasks: BackgroundTasks, current_user_id: str = Depends(get_current_user_id)):
    """
    Transforma o carrinho atual num pedido, processa o pagamento e divide os lucros.
    Recebe: {"address_id": "..."}
    """
    address_id = data.get("address_id")
    if not address_id:
        raise HTTPException(status_code=400, detail="O ID do endereço de entrega é obrigatório.")

    cart_data = await cart_service.get_full_cart(current_user_id)
    if not cart_data["items"]:
        raise HTTPException(status_code=400, detail="O carrinho está vazio.")
    
    # Prepara os itens para o serviço de pedidos
    items = [
        {"produtoId": str(i["product"].id), "quantidade": i["quantidade"]} 
        for i in cart_data["items"]
    ]
    
    # Cria o pedido com o endereço selecionado
    order = await order_service.create_order(current_user_id, items, cart_data["total"], address_id)
    
    # Processa o pagamento e distribuição (Lucros e Afiliados)
    success = await order_service.process_payment(str(order.id))
    if not success:
         raise HTTPException(
             status_code=400, 
             detail="Falha no pagamento. Verifique se tem saldo suficiente na carteira."
         )
    
    # Limpa o carrinho após checkout bem sucedido
    await cart_service.sync_cart(current_user_id, [], 0.0)
    
    # OLAP Analytics tracking via BackgroundTasks
    try:
        from integrations.olap.service import OLAPService
        from modules.users.model import User
        user = await User.find({"id": current_user_id}).first()
        gender = getattr(user, "gender", "UNKNOWN") if user else "UNKNOWN"
        age = getattr(user, "age", 0) if user else 0
        if user and hasattr(user, "social_links") and isinstance(user.social_links, dict):
            gender = user.social_links.get("gender", gender)
            age = user.social_links.get("age", age)

        order_id_str = str(order.id)
        # Track global order
        background_tasks.add_task(OLAPService.track_global_order, address_id, order_id_str, current_user_id)
        # Track order pattern
        background_tasks.add_task(OLAPService.track_order_pattern, order_id_str, gender, age, current_user_id)
        # Track purchases summary
        background_tasks.add_task(OLAPService.track_product_statistics_purchases_summary, order_id_str, current_user_id)
        
        # Track bench purchase for each unique bancada, and track product statistics purchases
        bancadas_seen = set()
        for item in order.items:
            bancada_id = item.get("bancada_id")
            if bancada_id and bancada_id not in bancadas_seen:
                bancadas_seen.add(bancada_id)
                background_tasks.add_task(OLAPService.track_bench_purchase, current_user_id, order_id_str, bancada_id)
            
            product_id = item.get("produtoId")
            quantity = item.get("quantidade", 1)
            if product_id:
                background_tasks.add_task(
                    OLAPService.track_product_statistics_purchases,
                    current_user_id,
                    order_id_str,
                    product_id,
                    quantity
                )
    except Exception as e:
        print(f"[OLAP]  Falha ao agendar eventos de compra: {e}")

    return {
        "status": "success", 
        "message": "Compra realizada com sucesso! Os lucros foram repartidos.",
        "order_id": str(order.id)
    }


@router.get("/courier/tasks", summary="Listar Tarefas do Entregador", description="Retorna todas as entregas que estão sob responsabilidade do entregador logado.")
async def list_courier_tasks(current_user_id: str = Depends(get_current_user_id)):
    """
    Lista todas as entregas atribuídas ao entregador logado.
    """
    from .model import Delivery
    tasks = await Delivery.find({
        "delivery_person_id": current_user_id,
        "status": {"$ne": "delivered"}
    }).populate("order_id").populate("bancada_id").all()
    
    return tasks

@router.get("/{order_id}/tracking", summary="Rastreio do Pedido", description="Permite ao cliente ver onde estão os entregadores e o status de cada item do seu pedido.")
async def get_order_tracking(
    order_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Retorna a localização em tempo real de todos os entregadores deste pedido.
    """
    from .model import Delivery, Order
    # Verifica se o pedido pertence ao usuário
    order = await Order.find({"id": order_id, "user_id": current_user_id}).first()
    if not order:
        raise HTTPException(status_code=404, detail="Pedido não encontrado.")
    
    deliveries = await Delivery.find({"order_id": order_id}).all()
    tracking_data = []
    
    for d in deliveries:
        tracking_data.append({
            "delivery_id": str(d.id),
            "bancada_id": d.bancada_id,
            "status": d.status,
            "current_location": {
                "lat": d.current_lat,
                "lng": d.current_lng
            },
            "last_update": d.last_location_update
        })
        
    return tracking_data

# --- Entregas ---

@router.post("/deliveries/{delivery_id}/assign", summary="Atribuir Entregador", description="A bancada escala um entregador específico para uma entrega, definindo a taxa de serviço.")
async def assign_delivery_person(
    delivery_id: str,
    data: dict, # {"delivery_person_id": "...", "delivery_fee": float}
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Atribui um entregador a uma entrega específica. Apenas OWNER ou ADMIN da bancada da entrega.
    """
    from .model import Delivery
    from modules.bancadas.service import bancada_service
    
    delivery = await Delivery.find({"id": delivery_id}).first()
    if not delivery:
        raise HTTPException(status_code=404, detail="Entrega não encontrada.")
        
    # Verifica se o entregador está verificado pelo Admin
    from modules.users.model import CourierProfile
    profile = await CourierProfile.find({"user_id": data["delivery_person_id"]}).first()
    if not profile or profile.status != "VERIFIED":
        raise HTTPException(
            status_code=400, 
            detail="Este entregador ainda não foi verificado pela administração da plataforma."
        )

    # Verifica permissão na bancada
    role = await bancada_service.get_user_role(str(delivery.bancada_id), current_user_id)
    if role not in ["OWNER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Sem permissão para gerir esta entrega.")
        
    dp_id = data.get("delivery_person_id")
    if not dp_id:
        raise HTTPException(status_code=400, detail="ID do entregador é obrigatório.")
        
    fee = data.get("delivery_fee", 0.0)
        
    return await order_service.assign_delivery_person(
        delivery_id, 
        dp_id, 
        str(delivery.bancada_id),
        fee=fee
    )

@router.post("/deliveries/{delivery_id}/pickup", summary="Confirmar Coleta", description="Entregador sinaliza que retirou o produto na bancada e está iniciando o trajeto.")
async def pickup_delivery(
    delivery_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """O entregador confirma a coleta do produto."""
    success = await order_service.pickup_delivery(delivery_id, current_user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Não foi possível confirmar a coleta.")
    return {"status": "success"}

@router.patch("/deliveries/{delivery_id}/location", summary="Atualizar GPS", description="O app do entregador envia as coordenadas GPS em tempo real para rastreio.")
async def update_location(
    delivery_id: str,
    data: dict, # {"lat": ..., "lng": ...}
    current_user_id: str = Depends(get_current_user_id)
):
    """O entregador atualiza sua posição GPS."""
    success = await order_service.update_delivery_location(
        delivery_id, data["lat"], data["lng"]
    )
    if not success:
        raise HTTPException(status_code=404, detail="Entrega não encontrada.")
    return {"status": "success"}

@router.post("/deliveries/{delivery_id}/complete", summary="Finalizar Entrega", description="Marca a entrega como concluída e processa o pagamento automático ao entregador e bancada.")
async def complete_delivery(
    delivery_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """O entregador finaliza a entrega no destino."""
    success = await order_service.complete_delivery(delivery_id)
    if not success:
        raise HTTPException(status_code=404, detail="Erro ao finalizar entrega.")
    return {"status": "success"}
