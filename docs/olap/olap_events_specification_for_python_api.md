# OLAP RabbitMQ Event Specification & Storage Mapping

This document defines the asynchronous event contracts between the Python backend (Publisher) and the TypeScript Node.js backend (Consumer) for real-time OLAP analytics and statistics tracking.

## Architecture Overview

1. **Exchange**: `olap-events.exchange` (Direct)
2. **Main Queue**: `olap-events` (Routing Key: `olap-events`)
3. **Dead Letter Exchange (DLX)**: `olap-events.dlx` -> `olap-events.dlq`
4. **Retry Mechanism**: Exponential backoff via TTL queues (`olap-events.retry.[delay]ms`)

---

## Event Contracts & Mongoose Mapping

Every message published to RabbitMQ must be a JSON object containing an `eventType` and a `data` payload.

### 1. Bench Visit (`bench_visit`)
Tracks when a user visits a specific bench/store.

* **Target M. Model**: `BenchStatisticsModel` (`bench_statistics` collection)
* **Python Publisher Payload**:
```json
{
  "eventType": "bench_visit",
  "data": {
    "user_id": "usr_987654321",
    "bench_id": "bench_123456",
    "timestamp": "2026-05-18T15:30:00.000Z"
  }
}
```

---

### 2. Bench Purchase (`bench_purchase`)
Tracks purchases made at a specific bench.

* **Target M. Model**: `BenchStatisticsPurchasesModel` (`bench_statistics_purchases` collection)
* **Python Publisher Payload**:
```json
{
  "eventType": "bench_purchase",
  "data": {
    "user_id": "usr_987654321",
    "order_id": "ord_555666777",
    "bench_id": "bench_123456",
    "time": "2026-05-18T15:35:12.000Z"
  }
}
```

---

### 3. Bench Rating (`bench_rating`)
Tracks user ratings left for a bench.

* **Target M. Model**: `BenchStatisticsInteractionsRatingsModel` (`bench_statistics_interactions_ratings` collection)
* **Python Publisher Payload**:
```json
{
  "eventType": "bench_rating",
  "data": {
    "rating_id": "rat_111222333",
    "bench_id": "bench_123456",
    "user_id": "usr_987654321",
    "rating": 5,
    "time": "2026-05-18T15:40:00.000Z"
  }
}
```

---

### 4. Bench Comment (`bench_comment`)
Tracks user comments on products.

* **Target M. Model**: `BenchStatisticsInteractionsCommentsModel` (`bench_statistics_interactions_comments` collection)
* **Python Publisher Payload**:
```json
{
  "eventType": "bench_comment",
  "data": {
    "comment_id": "com_444555666",
    "user_id": "usr_987654321",
    "product_id": "prod_888999000",
    "time": "2026-05-18T15:42:15.000Z"
  }
}
```

---

### 5. Affiliate Member Signup (`bench_statistics_affiliate`)
Tracks when a user accepts an invitation to join a bench as a member/affiliate.

* **Target M. Model**: `BenchStatisticsAffiliatesModel` (`bench_statistics_affiliates` collection)
* **Python Publisher Payload**:
```json
{
  "eventType": "bench_statistics_affiliate",
  "data": {
    "user_id": "usr_987654321",
    "bench_id": "bench_123456",
    "time": "2026-05-18T15:45:00.000Z"
  }
}
```

---

### 6. Global Order (`global_order`)
Tracks global purchase velocity and order addresses across the platform.

* **Target M. Model**: `BenchGlobalOrdersModel` (`bench_global_orders` collection)
* **Python Publisher Payload**:
```json
{
  "eventType": "global_order",
  "data": {
    "address_id": "addr_333222111",
    "order_id": "ord_555666777",
    "user_id": "usr_987654321",
    "time": "2026-05-18T15:35:12.000Z"
  }
}
```

---

### 7. Order Pattern (`order_pattern`)
Tracks demographic patterns (gender, age) associated with orders for advanced machine learning / OLAP filtering.

* **Target M. Model**: `BenchStatisticsOrderPatternModel` (`bench_statistics_order_pattern` collection)
* **Python Publisher Payload**:
```json
{
  "eventType": "order_pattern",
  "data": {
    "order_id": "ord_555666777",
    "gender": "FEMALE",
    "age": 28,
    "user_id": "usr_987654321",
    "time": "2026-05-18T15:35:12.000Z"
  }
}
```

---

### 8. Product View (`bench_product_view`)
Tracks when a user views a specific product at a bench.

* **Target M. Model**: `BenchStatisticsProductViewsModel` (`bench_statistics_product_views` collection)
* **Python Publisher Payload**:
```json
{
  "eventType": "bench_product_view",
  "data": {
    "product_id": "prod_888999000",
    "bench_id": "bench_123456",
    "user_id": "usr_987654321",
    "time": "2026-05-18T15:43:10.000Z"
  }
}
```

---

### 9. Product Statistics Stars (`product_statistics_stars`)
Tracks star rating events for products, detailing the rating user, product, bench, and timestamp.

* **Target M. Model**: `ProductStatisticsStarsModel` (`product_statistics_stars` collection)
* **Python Publisher Payload**:
```json
{
  "eventType": "product_statistics_stars",
  "data": {
    "user_id": "usr_987654321",
    "product_id": "prod_888999000",
    "bench_id": "bench_123456",
    "time": "2026-05-18T15:40:00.000Z"
  }
}
```

---

### 10. Product Statistics Purchases (`product_statistics_purchases`)
Tracks individual product purchases made as part of a successfully submitted order.

* **Target M. Model**: `ProductStatisticsPurchasesModel` (`product_statistics_purchases` collection)
* **Python Publisher Payload**:
```json
{
  "eventType": "product_statistics_purchases",
  "data": {
    "user_id": "usr_987654321",
    "order_id": "ord_555666777",
    "product_id": "prod_888999000",
    "quantity": 2,
    "time": "2026-05-18T15:35:12.000Z"
  }
}
```

---

### 11. Product Statistics Ratings (`product_statistics_ratings`)
Tracks product evaluations linking evaluation ratings, evaluations, and users.

* **Target M. Model**: `ProductStatisticsRatingsModel` (`product_statistics_ratings` collection)
* **Python Publisher Payload**:
```json
{
  "eventType": "product_statistics_ratings",
  "data": {
    "productEvaluation_id": "rat_111222333",
    "product_id": "prod_888999000",
    "user_id": "usr_987654321",
    "time": "2026-05-18T15:40:00.000Z"
  }
}
```

---

### 12. Product Statistics Purchases Summary (`product_statistics_purchases_summary`)
Tracks user purchase summaries to register purchase timestamps.

* **Target M. Model**: `ProductStatisticsPurchasesSummaryModel` (`product_statistics_purchases_summary` collection)
* **Python Publisher Payload**:
```json
{
  "eventType": "product_statistics_purchases_summary",
  "data": {
    "order_id": "ord_555666777",
    "user_id": "usr_987654321",
    "first_purchase_time": "2026-05-18T15:35:12.000Z"
  }
}
```

---

### 13. Product Statistics Users Reached (`product_statistics_users_reached`)
Tracks the unique users or reaches that saw a specific product.

* **Target M. Model**: `ProductStatisticsUsersReachedModel` (`product_statistics_reached` or `product_statistics_users_reached` collection)
* **Python Publisher Payload**:
```json
{
  "eventType": "product_statistics_users_reached",
  "data": {
    "product_id": "prod_888999000",
    "user_id": "usr_987654321",
    "bench_id": "bench_123456",
    "time": "2026-05-18T15:35:12.000Z"
  }
}
```

---

## Analytical API Endpoints

### 1. Retrieve Main Metrics (`GET /api/analytics/main_metrics`)
Calculates platform and bench performance metrics over a dynamic window of days, comparing them to the previous period of the exact same duration.

* **Query Parameters**:
  - `days`: (Optional, Default: `7`) Number of days to analyze. Accepts any integer > 0 (e.g. `7`, `30`, `180`).
  - `benchId`: (Optional) Filter results for a specific bench. If omitted, returns global statistics.

* **Percentage Comparison Formula**:
  $$\% \text{ Change} = \frac{V_a - V_p}{V_a} \times 100$$
  *Where:*
  - $V_a$ (Actual Value): The metric sum during the current period (e.g., last 7 days).
  - $V_p$ (Past Value): The metric sum during the previous matching period (e.g., 7 days prior to those 7 days).
  
  *Note:* The calculation is formatted as a rounded string (e.g. `"+15.42%"` or `"-8.50%"`) and provides directionality (`"increase" | "decrease" | "no_change"`).

* **JSON Response Format**:
```json
{
  "filter": {
    "days": 7,
    "benchId": "bench_123456",
    "currentPeriod": {
      "start": "2026-05-11T16:00:00.000Z",
      "end": "2026-05-18T16:00:00.000Z"
    },
    "pastPeriod": {
      "start": "2026-05-04T16:00:00.000Z",
      "end": "2026-05-11T16:00:00.000Z"
    }
  },
  "metrics": {
    "visits": {
      "actual": 150,
      "past": 120,
      "percentage": 20,
      "direction": "increase",
      "label": "+20.00%"
    },
    "purchases": {
      "actual": 45,
      "past": 50,
      "percentage": 11.11,
      "direction": "decrease",
      "label": "-11.11%"
    },
    "ratings": {
      "actual": {
        "count": 30,
        "average": 4.5,
        "breakdown": {
          "1": 1,
          "2": 1,
          "3": 3,
          "4": 7,
          "5": 18
        }
      },
      "past": {
        "count": 25,
        "average": 4.2,
        "breakdown": {
          "1": 1,
          "2": 1,
          "3": 3,
          "4": 8,
          "5": 12
        }
      },
      "countChange": {
        "percentage": 16.67,
        "direction": "increase",
        "label": "+16.67%"
      },
      "averageChange": {
        "percentage": 6.67,
        "direction": "increase",
        "label": "+6.67%"
      }
    },
    "comments": {
      "actual": 12,
      "past": 10,
      "percentage": 16.67,
      "direction": "increase",
      "label": "+16.67%"
    },
    "affiliates": {
      "actual": 85,
      "past": 85,
      "percentage": 0,
      "direction": "no_change",
      "label": "0.00%"
    },
    "productViews": {
      "actual": 340,
      "past": 280,
      "percentage": 17.65,
      "direction": "increase",
      "label": "+17.65%"
    }
  }
}
```

---

## Python Publisher Implementation Example (Pika / Celery / FastStream)

```python
import json
import pika
from datetime import datetime

def publish_olap_event(event_type: str, data_payload: dict):
    connection = pika.BlockingConnection(pika.URLParameters("amqp://localhost"))
    channel = connection.channel()
    
    # Ensure exchange exists
    exchange_name = "olap-events.exchange"
    channel.exchange_declare(exchange=exchange_name, exchange_type="direct", durable=True)
    
    message = {
        "eventType": event_type,
        "data": data_payload
    }
    
    channel.basic_publish(
        exchange=exchange_name,
        routing_key="olap-events",
        body=json.dumps(message),
        properties=pika.BasicProperties(
            delivery_mode=pika.spec.PERSISTENT_DELIVERY_MODE,
            content_type="application/json"
        )
    )
    connection.close()
```
