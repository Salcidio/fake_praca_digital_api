import json
import logging
import aio_pika
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from core.config import settings

logger = logging.getLogger(__name__)

class OLAPService:
    _connection: Optional[aio_pika.RobustConnection] = None
    _channel: Optional[aio_pika.Channel] = None
    _exchange: Optional[aio_pika.RobustExchange] = None

    @classmethod
    async def get_exchange(cls) -> Optional[aio_pika.RobustExchange]:
        if cls._exchange is not None and cls._connection and not cls._connection.is_closed:
            return cls._exchange

        try:
            # Establish robust connection
            cls._connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
            cls._channel = await cls._connection.channel()
            
            # Ensure exchange exists as specified: olap-events.exchange (Direct, durable=True)
            cls._exchange = await cls._channel.declare_exchange(
                name="olap-events.exchange",
                type=aio_pika.ExchangeType.DIRECT,
                durable=True
            )
            return cls._exchange
        except Exception as e:
            logger.error(f"[OLAPService] Failed to connect to RabbitMQ at {settings.RABBITMQ_URL}: {e}")
            return None
  
    @classmethod
    async def publish_event(cls, event_type: str, data_payload: Dict[str, Any]) -> None:
        """
        Asynchronously publishes an event to the OLAP RabbitMQ exchange.
        Fail-Silent with Graceful Exception Logging.
        """
        try:
            exchange = await cls.get_exchange()
            if not exchange:
                logger.warning(f"[OLAPService] Cannot publish event '{event_type}': RabbitMQ exchange unavailable.")
                return

            message_body = {
                "eventType": event_type,
                "data": data_payload
            }

            message = aio_pika.Message(
                body=json.dumps(message_body).encode("utf-8"),
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                content_type="application/json",
                headers={"x-published-at": datetime.now(timezone.utc).isoformat()}
            )

            await exchange.publish(
                message,
                routing_key="olap-events"
            )
            logger.debug(f"[OLAPService] Successfully published event '{event_type}'.")
        except Exception as e:
            # Fail-Silent with Graceful Exception Logging
            logger.error(f"[OLAPService] Unhandled exception while publishing event '{event_type}': {e}", exc_info=True)

    @classmethod
    async def track_bench_visit(cls, user_id: str, bench_id: str) -> None:
        """Tracks when a user visits a specific bench/store."""
        payload = {
            "user_id": str(user_id),
            "bench_id": str(bench_id),
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }
        await cls.publish_event("bench_visit", payload)

    @classmethod
    async def track_bench_purchase(cls, user_id: str, order_id: str, bench_id: str) -> None:
        """Tracks purchases made at a specific bench."""
        payload = {
            "user_id": str(user_id),
            "order_id": str(order_id),
            "bench_id": str(bench_id),
            "time": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }
        await cls.publish_event("bench_purchase", payload)

    @classmethod
    async def track_bench_rating(cls, rating_id: str, bench_id: str, user_id: str, rating: float) -> None:
        """Tracks user ratings left for a bench."""
        payload = {
            "rating_id": str(rating_id),
            "bench_id": str(bench_id),
            "user_id": str(user_id),
            "rating": float(rating) if rating else 0.0,
            "time": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }
        await cls.publish_event("bench_rating", payload)

    @classmethod
    async def track_bench_comment(cls, comment_id: str, user_id: str, product_id: str) -> None:
        """Tracks user comments on products."""
        payload = {
            "comment_id": str(comment_id),
            "user_id": str(user_id),
            "product_id": str(product_id),
            "time": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }
        await cls.publish_event("bench_comment", payload)

    @classmethod
    async def track_bench_affiliate(cls, user_id: str, bench_id: str) -> None:
        """Tracks when a user accepts an invitation to join a bench as a member/affiliate."""
        payload = {
            "user_id": str(user_id),
            "bench_id": str(bench_id),
            "time": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }
        await cls.publish_event("bench_statistics_affiliate", payload)

    @classmethod
    async def track_bench_product_view(cls, product_id: str, bench_id: str, user_id: str) -> None:
        """Tracks when a user views a specific product at a bench."""
        payload = {
            "product_id": str(product_id),
            "bench_id": str(bench_id),
            "user_id": str(user_id or "anonymous"),
            "time": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }
        await cls.publish_event("bench_product_view", payload)

    @classmethod
    async def track_product_user_reached(cls, product_id: str, user_id: str, bench_id: str) -> None:
        """Tracks when a user views/reaches a product."""
        payload = {
            "product_id": str(product_id),
            "user_id": str(user_id or "anonymous"),
            "bench_id": str(bench_id),
            "time": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }
        await cls.publish_event("product_statistics_users_reached", payload)

    @classmethod
    async def track_global_order(cls, address_id: str, order_id: str, user_id: str) -> None:
        """Tracks global purchase velocity and order addresses across the platform."""
        payload = {
            "address_id": str(address_id),
            "order_id": str(order_id),
            "user_id": str(user_id),
            "time": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }
        await cls.publish_event("global_order", payload)

    @classmethod
    async def track_order_pattern(cls, order_id: str, gender: str, age: int, user_id: str) -> None:
        """Tracks demographic patterns (gender, age) associated with orders for advanced machine learning / OLAP filtering."""
        payload = {
            "order_id": str(order_id),
            "gender": str(gender).upper(),
            "age": int(age) if age else 0,
            "user_id": str(user_id),
            "time": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }
        await cls.publish_event("order_pattern", payload)

    @classmethod
    async def track_product_statistics_stars(cls, user_id: str, product_id: str, bench_id: str) -> None:
        """Tracks rating stars details for products."""
        payload = {
            "user_id": str(user_id or "anonymous"),
            "product_id": str(product_id),
            "bench_id": str(bench_id),
            "time": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }
        await cls.publish_event("product_statistics_stars", payload)

    @classmethod
    async def track_product_statistics_purchases(cls, user_id: str, order_id: str, product_id: str, quantity: int) -> None:
        """Tracks individual product purchases in an order."""
        payload = {
            "user_id": str(user_id or "anonymous"),
            "order_id": str(order_id),
            "product_id": str(product_id),
            "quantity": int(quantity),
            "time": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }
        await cls.publish_event("product_statistics_purchases", payload)

    @classmethod
    async def track_product_statistics_ratings(cls, productEvaluation_id: str, product_id: str, user_id: str) -> None:
        """Tracks product evaluation ratings details."""
        payload = {
            "productEvaluation_id": str(productEvaluation_id),
            "product_id": str(product_id),
            "user_id": str(user_id or "anonymous"),
            "time": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }
        await cls.publish_event("product_statistics_ratings", payload)

    @classmethod
    async def track_product_statistics_purchases_summary(cls, order_id: str, user_id: str, first_purchase_time: Optional[str] = None) -> None:
        """Tracks summary of purchase for users."""
        time_str = first_purchase_time or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        payload = {
            "order_id": str(order_id),
            "user_id": str(user_id or "anonymous"),
            "first_purchase_time": time_str
        }
        await cls.publish_event("product_statistics_purchases_summary", payload)

    @classmethod
    async def close(cls) -> None:
        if cls._connection and not cls._connection.is_closed:
            await cls._connection.close()
            cls._connection = None
            cls._channel = None
            cls._exchange = None

