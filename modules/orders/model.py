from enum import Enum
from datetime import datetime
from tabernacleorm import Model, StringField, FloatField, IntegerField, DateTimeField, ForeignKey, JSONField
from typing import Optional, List

class OrderStatus(str, Enum):
    PENDING = "pending"
    PAID = "paid"
    PROCESSING = "processing"
    DELIVERED = "delivered"
    READY_FOR_PICKUP = "ready_for_pickup"
    IN_TRANSIT = "in_transit"
    CANCELLED = "cancelled"

class Order(Model):
    """
    Representa um pedido realizado por um utilizador.
    """
    user_id: str = ForeignKey(to="users", on_delete="CASCADE")
    total: float = FloatField()
    status: str = StringField(default=OrderStatus.PENDING)
    items: List[dict] = JSONField(default=[]) # [{produtoId, quantidade, preco_unitario, bancada_id}]
    address_id: Optional[str] = ForeignKey(to="user_addresses", on_delete="SET_NULL", nullable=True, default=None)
    
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)

    class Meta:
        collection = "orders"
        table = "orders"

class DeliveryStatus(str, Enum):
    PENDING = "pending"
    PICKED_UP = "picked_up"
    DELIVERED = "delivered"

class Delivery(Model):
    """
    Gestão de entrega separada por cada bancada participante num pedido.
    """
    order_id: str = ForeignKey(to="orders", on_delete="CASCADE")
    bancada_id: str = ForeignKey(to="bancadas", on_delete="CASCADE")
    delivery_person_id: Optional[str] = ForeignKey(to="users", on_delete="SET_NULL", nullable=True, default=None)
    delivery_fee: float = FloatField(default=0.0) # Valor a ser pago ao entregador
    status: str = StringField(default=DeliveryStatus.PENDING)
    # Rastreio em tempo real do entregador
    current_lat: Optional[float] = FloatField(nullable=True, default=None)
    current_lng: Optional[float] = FloatField(nullable=True, default=None)
    last_location_update: Optional[datetime] = DateTimeField(nullable=True, default=None)
    
    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)

    class Meta:
        collection = "deliveries"
        table = "deliveries"
