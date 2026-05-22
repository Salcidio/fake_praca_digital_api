# OLAP RabbitMQ Analytics Integration Guide

This document details the architectural design, configuration, service implementation, and endpoint hooks for the asynchronous OLAP Analytics event streaming pipeline integrated into the Praça Digital FastAPI backend.

---

## 🏛️ Architecture & Design Principles

The OLAP integration is built to capture critical platform events in real-time and stream them to an analytical data warehouse (OLAP) via RabbitMQ without impacting the performance or reliability of user-facing REST APIs.

```mermaid
graph LR
    A[FastAPI Controllers] -->|BackgroundTasks| B(OLAPService)
    B -->|aio-pika / Non-blocking| C[RabbitMQ: olap-events.exchange]
    C -->|Direct Binding| D[olap-events Queue]
    D -->|Consumed by| E[TypeScript Scraper / MongoDB OLAP]
```

### Key Design Decisions:

1. **Asynchronous & Non-Blocking (`aio-pika`):** Utilizes `aio-pika` under the hood to ensure that publishing messages to RabbitMQ operates entirely asynchronously, avoiding blocking the main ASGI event loop.
2. **Decoupling via `BackgroundTasks`:** All event tracking invocations are delegated to FastAPI's `BackgroundTasks`. This ensures the HTTP response is returned immediately to the client while the analytics event is processed and published in the background.
3. **Fail-Silent Resilience:** To guarantee core platform availability, `OLAPService` implements a fail-silent pattern. If the RabbitMQ broker is unreachable or network timeouts occur, errors are gracefully logged (`[OLAP]  Falha ao publicar evento...`) rather than throwing HTTP exceptions that would disrupt user transactions.
4. **Connection Pooling & Lifecycle:** Maintains a persistent, reusable connection and channel pool initialized on first use and cleanly closed during the FastAPI application shutdown event.

---

## ⚙️ Configuration & Lifecycle Management

### 1. Environment Configuration (`core/config.py`)

The RabbitMQ connection string is managed via Pydantic settings.

- **Setting:** `RABBITMQ_URL`
- **Default:** `amqp://localhost`
- **Usage:** Injected into `OLAPService` dynamically from `settings.RABBITMQ_URL`.

### 2. Application Lifecycle (`main.py`)

To prevent connection leaks and ensure clean termination, an explicit shutdown handler is registered in `main.py`:

```python
@application.on_event("shutdown")
async def shutdown_event():
    print("Shutting down application...")
    try:
        from integrations.olap.service import OLAPService
        await OLAPService.close()
        print("OLAPService RabbitMQ connection closed successfully.")
    except Exception as e:
        print(f"Error closing OLAPService connection: {e}")
```

---

## 🛠️ Service Implementation (`integrations/olap/service.py`)

The centralized `OLAPService` class encapsulates all logic for connecting to RabbitMQ, declaring the exchange, and publishing structured JSON payloads.

- **Exchange Name:** `olap-events.exchange`
- **Exchange Type:** `direct` (Durable)
- **Routing Key:** `olap.event`

### Event Publishing Methods:

| Method                                       | Parameters                                                            | Event Type                             | Description                                                           |
| :------------------------------------------- | :-------------------------------------------------------------------- | :------------------------------------- | :-------------------------------------------------------------------- |
| `track_bench_visit`                          | `user_id: str`, `bench_id: str`                                       | `bench_visit`                          | Captures visits to a bancada page (both authenticated and anonymous). |
| `track_bench_purchase`                       | `user_id: str`, `order_id: str`, `bench_id: str`                      | `bench_purchase`                       | Captures items purchased from a specific bancada during checkout.     |
| `track_bench_rating`                         | `rating_id: str`, `bench_id: str`, `user (id): str`                   | `bench_rating`                         | Captures 1-5 star ratings submitted for a bancada's product.          |
| `track_bench_comment`                        | `comment_id: str`, `user_id: str`, `product_id: str`                  | `bench_comment`                        | Captures text comments/reviews submitted on products.                 |
| `track_bench_affiliate`                      | `user_id: str`, `bench_id: str`                                       | `bench_statistics_affiliate`           | Captures when a user accepts an invitation to join a bench.           |
| `track_global_order`                         | `address_id: str`, `order_id: str`, `user_id: str`                    | `global_order`                         | Captures platform-wide order velocity and delivery locations.         |
| `track_order_pattern`                        | `order_id: str`, `gender: str`, `age: int`, `user_id: str`            | `order_pattern`                        | Captures demographic purchasing patterns across orders.               |
| `track_product_statistics_stars`             | `user_id: str`, `product_id: str`, `bench_id: str`                    | `product_statistics_stars`             | Tracks rating stars details for products.                             |
| `track_product_statistics_purchases`         | `user_id: str`, `order_id: str`, `product_id: str`, `quantity: int`   | `product_statistics_purchases`         | Tracks individual product purchases in an order.                      |
| `track_product_statistics_ratings`           | `productEvaluation_id: str`, `product_id: str`, `user_id: str`        | `product_statistics_ratings`           | Tracks product evaluation ratings details.                            |
| `track_product_statistics_purchases_summary` | `order_id: str`, `user_id: str`, `first_purchase_time: Optional[str]` | `product_statistics_purchases_summary` | Tracks summary of purchase for users.                                 |
| `track_product_user_reached`                 | `product_id: str`, `user_id: str`, `bench_id: str`                    | `product_statistics_users_reached`     | Tracks the users who reached/saw a product.                           |

---

## 📍 Controller Hook Points

The table below pinpoints exactly where each OLAP event is triggered across the FastAPI module controllers.

### 1. Bancadas Module (`modules/bancadas/controller.py` & `service.py`)

- **Endpoint 1:** `GET /api/v1/bancadas/{identifier}` (`get_bancada_detail`)
  - **Event Hooked:** `bench_visit`
  - **Implementation:**
    ```python
    background_tasks.add_task(OLAPService.track_bench_visit, current_user_id or "anonymous", str(bancada.id))
    ```

- **Endpoint 2:** `POST /api/v1/bancadas/invitations/{invitation_id}/accept` (`accept_invitation`)
  - **Event Hooked:** `bench_statistics_affiliate`
  - **Implementation (in `service.py`):**
    ```python
    asyncio.create_task(OLAPService.track_bench_affiliate(
        user_id=str(invitation.user_id),
        bench_id=str(invitation.bancada_id)
    ))
    ```

### 2. Orders Module (`modules/orders/controller.py`)

- **Endpoint:** `POST /api/v1/orders/checkout` (`checkout`)
- **Events Hooked:** `global_order`, `order_pattern`, `bench_purchase`, `product_statistics_purchases`, `product_statistics_purchases_summary`
- **Implementation:**

  ```python
  # Global Order, Demographics & Purchase Summary
  background_tasks.add_task(OLAPService.track_global_order, address_id, order_id_str, current_user_id)
  background_tasks.add_task(OLAPService.track_order_pattern, order_id_str, gender, age, current_user_id)
  background_tasks.add_task(OLAPService.track_product_statistics_purchases_summary, order_id_str, current_user_id)

  # Bench Purchase & Product Purchases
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
  ```

### 3. Products Module (`modules/products/controller.py` & `evaluation_service.py`)

- **Endpoint 1:** `GET /api/v1/products/{product_id}` (`get_product`)
  - **Events Hooked:** `bench_product_view`, `product_statistics_users_reached`
  - **Implementation:**
    ```python
    background_tasks.add_task(
        OLAPService.track_bench_product_view,
        str(product.id),
        bancada_id,
        current_user_id or "anonymous"
    )
    background_tasks.add_task(
        OLAPService.track_product_user_reached,
        str(product.id),
        current_user_id or "anonymous",
        bancada_id
    )
    ```

- **Endpoint 2:** `POST /api/v1/products/{product_id}/avaliations` (`create_evaluation`)
  - **Events Hooked:** `bench_rating`, `bench_comment`, `product_statistics_stars`, `product_statistics_ratings`
  - **Implementation (in `evaluation_service.py`):**
    ```python
    background_tasks.add_task(OLAPService.track_bench_rating, str(evaluation.id), bancada_id_str, user_id)
    background_tasks.add_task(OLAPService.track_product_statistics_stars, user_id, product_id, bancada_id_str)
    background_tasks.add_task(OLAPService.track_product_statistics_ratings, str(evaluation.id), product_id, user_id)
    if comment:
        background_tasks.add_task(OLAPService.track_bench_comment, str(evaluation.id), user_id, product_id)
    ```

---

## 🧪 Verification & Troubleshooting

### Roteiro de Teste Local

1. **Verificar Broker RabbitMQ:**
   Certifique-se de que o RabbitMQ está rodando localmente na porta padrão `5672` (painel de gerência em `http://localhost:15672`).
2. **Inspecionar Logs do Uvicorn:**
   Ao realizar requisições nos endpoints mapeados acima, verifique a ausência de erros no console. Caso o RabbitMQ esteja desligado, você verá o log de aviso gracioso:
   ```text
   [OLAP]  Falha ao publicar evento 'bench_visit': [Errno 111] Connect call failed ('127.0.0.1', 5672)
   ```
3. **Validar Mensagens na Fila:**
   No painel do RabbitMQ, acesse a aba **Exchanges** -> `olap-events.exchange` ou **Queues** -> `olap-events` para verificar se as mensagens estão sendo enfileiradas com o formato correto:
   ```json
   {
     "eventType": "bench_visit",
     "data": {
       "user_id": "usr_12345",
       "bench_id": "bench_67890",
       "timestamp": "2026-05-18T16:30:00.000Z"
     }
   }
   ```
