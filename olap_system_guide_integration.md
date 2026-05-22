# OLAP System Integration Guide

This document describes the Online Analytical Processing (OLAP) system implemented in the backend, detailing its APIs, data models, and response structures. Use this guide to prompt a frontend LLM (e.g., to generate Flutter/Dart widgets, state management, or charts).

---

## 1. Overview of the OLAP System
The OLAP service aggregates usage, interaction, and purchase data across different periods (e.g., comparing the current period of $N$ days to the previous period of $N$ days). It supports filtering globally or by a specific **Bench** (storefront/stand).

---

## 2. API Endpoints

### Endpoint 1: Get Main Metrics
* **URL**: `/api/analytics/metrics`
* **Method**: `GET`
* **Auth**: Required (Bearer Token)
* **Query Parameters**:
  * `days` (integer, default: `7`): The time window in days to analyze.
  * `benchId` (string, optional): Filter metrics for a specific bench. If omitted, global platform metrics are returned.

#### Response Structure (`200 OK`)
The endpoint returns a structured JSON payload consisting of a `filter` object and a `metrics` object.

```json
{
  "filter": {
    "days": 7,
    "benchId": "bench_uuid_or_null",
    "currentPeriod": {
      "start": "2026-05-13T12:00:00.000Z",
      "end": "2026-05-20T12:00:00.000Z"
    },
    "pastPeriod": {
      "start": "2026-05-06T12:00:00.000Z",
      "end": "2026-05-13T12:00:00.000Z"
    }
  },
  "metrics": {
    "productViews": { "actual": 120, "past": 100, "timelineActual": [10, 15, 20, 15, 30, 20, 10], "timelinePast": [5, 12, 18, 22, 15, 18, 10], "percentage": 20.0, "direction": "increase", "label": "+20.00%" },
    "benchVisits": { "actual": 250, "past": 300, "timelineActual": [...], "timelinePast": [...], "percentage": 16.67, "direction": "decrease", "label": "-16.67%" },
    "benchPurchases": { ... },
    "benchRatings": {
      "actual": {
        "count": 50,
        "average": 4.5,
        "breakdown": { "1": 1, "2": 2, "3": 5, "4": 12, "5": 30 }
      },
      "past": {
        "count": 40,
        "average": 4.2,
        "breakdown": { "1": 2, "2": 3, "3": 8, "4": 10, "5": 17 }
      },
      "timelineCountActual": [1, 2, 5, ...],
      "timelineCountPast": [0, 3, 2, ...],
      "timelineAverageActual": [4.0, 4.5, 4.2, ...],
      "timelineAveragePast": [3.5, 4.0, 4.5, ...],
      "countChange": { "percentage": 25.0, "direction": "increase", "label": "+25.00%" },
      "averageChange": { "percentage": 7.14, "direction": "increase", "label": "+7.14%" }
    },
    "benchComments": { ... },
    "benchAffiliates": { ... },
    "productStars": { ... },
    "productPurchases": {
      "actual": 100,
      "past": 80,
      "actualQuantity": 150,
      "pastQuantity": 120,
      "timelineActual": [...],
      "timelinePast": [...],
      "timelineQuantityActual": [...],
      "timelineQuantityPast": [...],
      "percentage": 25.0,
      "direction": "increase",
      "label": "+25.00%"
    },
    "productRatings": { ... },
    "productPurchasesSummary": { ... },
    "productUsersReached": { ... }
  }
}
```

---

## 3. Metric Types & Data Shapes

### A. Simple Metrics (e.g., `productViews`, `benchVisits`, `benchComments`, etc.)
These represent a straightforward count of events over time.
```json
{
  "actual": 120,
  "past": 100,
  "timelineActual": [10, 15, 20, 15, 30, 20, 10], // Day-by-day counts for current period
  "timelinePast": [5, 12, 18, 22, 15, 18, 10],     // Day-by-day counts for comparison period
  "percentage": 20.0,                              // Absolute change percentage
  "direction": "increase",                         // "increase" | "decrease" | "no_change"
  "label": "+20.00%"                               // Formatted human-readable string
}
```

### B. Rating Metric (`benchRatings`)
This metric encapsulates counts, averages, star distributions, and timelines for ratings.
```json
{
  "actual": {
    "count": 50,
    "average": 4.5,
    "breakdown": {
      "1": 1,
      "2": 2,
      "3": 5,
      "4": 12,
      "5": 30
    }
  },
  "past": {
    "count": 40,
    "average": 4.2,
    "breakdown": { ... }
  },
  "timelineCountActual": [...],
  "timelineCountPast": [...],
  "timelineAverageActual": [...],
  "timelineAveragePast": [...],
  "countChange": { "percentage": 25.0, "direction": "increase", "label": "+25.00%" },
  "averageChange": { "percentage": 7.14, "direction": "increase", "label": "+7.14%" }
}
```
* **breakdown**: Distributes the count of ratings into 1-to-5 star brackets.
* **timelineAverageActual/Past**: Traces how the average rating evolved per day over the period.

### C. Purchase Quantities (`productPurchases`)
In addition to the order transaction count, this tracks the raw sum of items sold.
* `actual` / `past`: Total number of orders containing products.
* `actualQuantity` / `pastQuantity`: Total count of individual product units sold.
* `timelineQuantityActual` / `timelineQuantityPast`: Timelines of unit quantities sold.

---

## 4. Analytical Tables API
For rendering raw logs, data tables, or details screens:
* **URL**: `/api/analytics/table/:tableName`
* **Method**: `GET`
* **Path Parameter (`tableName`)**:
  * `bench_statistics` (Visits)
  * `bench_statistics_purchases`
  * `bench_statistics_interactions_ratings`
  * `bench_statistics_interactions_comments`
  * `bench_statistics_affiliates`
  * `bench_global_orders`
  * `bench_statistics_order_pattern` (Age/gender demographics)
  * `bench_statistics_product_views`
  * `product_statistics_stars`
  * `product_statistics_purchases`
  * `product_statistics_ratings`
  * `product_statistics_purchases_summary`
  * `product_statistics_users_reached`
* **Query Parameters**:
  * `limit` (int, default: 100, max: 1000)
  * `skip` (int, default: 0)
  * `benchId` (string, optional)
  * `userId` (string, optional)
  * `productId` (string, optional)

#### Response Structure (`200 OK`)
```json
{
  "table": "bench_statistics",
  "pagination": {
    "total": 1250,
    "limit": 100,
    "skip": 0
  },
  "records": [
    {
      "_id": "...",
      "bench_id": "...",
      "user_id": "...",
      "timestamp": "2026-05-20T12:00:00.000Z"
    }
  ]
}
```

---

## 5. Dart / Flutter Frontend Implementation Prompts

If you feed the following snippet to your frontend LLM, it will understand how to model and build widgets for this OLAP service.

### Recommended Dart Models
```dart
class MetricChange {
  final double percentage;
  final String direction; // 'increase' | 'decrease' | 'no_change'
  final String label;

  MetricChange({required this.percentage, required this.direction, required this.label});

  factory MetricChange.fromJson(Map<String, dynamic> json) {
    return MetricChange(
      percentage: (json['percentage'] as num).toDouble(),
      direction: json['direction'] as String,
      label: json['label'] as String,
    );
  }
}

class SimpleMetric {
  final int actual;
  final int past;
  final List<int> timelineActual;
  final List<int> timelinePast;
  final double percentage;
  final String direction;
  final String label;

  SimpleMetric({
    required this.actual,
    required this.past,
    required this.timelineActual,
    required this.timelinePast,
    required this.percentage,
    required this.direction,
    required this.label,
  });

  factory SimpleMetric.fromJson(Map<String, dynamic> json) {
    return SimpleMetric(
      actual: json['actual'] as int,
      past: json['past'] as int,
      timelineActual: List<int>.from(json['timelineActual'] ?? []),
      timelinePast: List<int>.from(json['timelinePast'] ?? []),
      percentage: (json['percentage'] as num).toDouble(),
      direction: json['direction'] as String,
      label: json['label'] as String,
    );
  }
}

class RatingStats {
  final int count;
  final double average;
  final Map<int, int> breakdown;

  RatingStats({required this.count, required this.average, required this.breakdown});

  factory RatingStats.fromJson(Map<String, dynamic> json) {
    var rawBreakdown = json['breakdown'] as Map<String, dynamic>? ?? {};
    Map<int, int> typedBreakdown = {};
    rawBreakdown.forEach((key, value) {
      typedBreakdown[int.parse(key)] = value as int;
    });

    return RatingStats(
      count: json['count'] as int,
      average: (json['average'] as num).toDouble(),
      breakdown: typedBreakdown,
    );
  }
}

class BenchRatingsMetric {
  final RatingStats actual;
  final RatingStats past;
  final List<int> timelineCountActual;
  final List<int> timelineCountPast;
  final List<double> timelineAverageActual;
  final List<double> timelineAveragePast;
  final MetricChange countChange;
  final MetricChange averageChange;

  // Constructor and factory ...
}
```

### UI Implementation Instructions
1. **Trend Cards**: Render the `label` string using green color for `direction == 'increase'`, red color for `direction == 'decrease'`, and grey for `no_change`. Show arrow icons matching the direction.
2. **Charts**: Plot `timelineActual` against `timelinePast` on a multi-line chart (e.g., using `fl_chart`) to visualize period-over-period performance (solid line for current period, dashed or transparent line for past period).
3. **Rating Bars**: Render the `breakdown` map as horizontal bar indicators with percentages relative to the total rating count.
