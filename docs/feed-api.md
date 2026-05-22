# Feed API — Mobile Integration Guide

> **Base URL:** `/api/v1/feed`
> **Auth:** Optional Bearer token. When provided, the feed personalises results based on user preferences.

---

## Overview

The Feed module exposes two endpoints:

| Endpoint          | Purpose                                             | Auth     |
| ----------------- | --------------------------------------------------- | -------- |
| `GET /`           | Discovery feed — products + stories (scored/ranked) | Optional |
| `GET /mobile`     | Mobile feed — products + ads (interleaved)          | Optional |

For **mobile app integration**, focus on the `/mobile` endpoint.

---

## Data Models

### Pagination

| Field      | Type      | Description                            |
| ---------- | --------- | -------------------------------------- |
| `total`    | `number`  | Total items across all pages           |
| `page`     | `number`  | Current page (1-based)                 |
| `size`     | `number`  | Items per page                         |
| `has_more` | `boolean` | `true` if more pages are available     |

### MobileFeedItem

Each item in the mobile feed array has this shape:

| Field  | Type                  | Description                              |
| ------ | --------------------- | ---------------------------------------- |
| `type` | `"PRODUCT"` \| `"AD"` | Discriminator for rendering logic        |
| `data` | `Product` or `Ad`     | The full object (see schemas below)      |

### Product (inside `data` when `type === "PRODUCT"`)

| Field                    | Type               | Nullable | Description                                       |
| ------------------------ | ------------------ | -------- | ------------------------------------------------- |
| `id`                     | `string`           | ❌        | Unique product ID                                 |
| `bancada_id`             | `string` or object | ❌        | Bancada FK (populated with bancada object)        |
| `nome`                   | `string`           | ❌        | Product name                                      |
| `preco`                  | `number`           | ❌        | Price                                             |
| `modo_venda`             | `string`           | ❌        | `"imediata"` \| `"live_only"` \| `"lote"` \| `"encomenda"` |
| `disponivel_ate`         | `datetime \| null` | ✅        | Availability deadline                             |
| `quantidade_lote`        | `number \| null`   | ✅        | Batch quantity (for `lote` mode)                  |
| `status`                 | `string`           | ❌        | `"available"` \| `"out_of_stock"` \| `"paused"` \| `"deleted"` |
| `score`                  | `number`           | ❌        | Engagement/popularity score                       |
| `descricao`              | `string \| null`   | ✅        | Product description                               |
| `media`                  | `string[]`         | ❌        | Array of image/video URLs                         |
| `categoria_produto_id`   | `string \| null`   | ✅        | Product category FK                               |
| `percentagem_afiliacao`  | `number`           | ❌        | Affiliation percentage                            |
| `bancada_owner_id`       | `string \| null`   | ✅        | Original bancada (if shared/affiliated)           |
| `parent_id`              | `string \| null`   | ✅        | Original product (if copy/affiliated)             |
| `rating_avg`             | `number`           | ❌        | Average rating (0–5)                              |
| `rating_count`           | `number`           | ❌        | Number of ratings                                 |
| `sales_count`            | `number`           | ❌        | Number of sales                                   |
| `created_at`             | `datetime`         | ✅        | Creation timestamp                                |
| `updated_at`             | `datetime`         | ✅        | Last update timestamp                             |

### Ad (inside `data` when `type === "AD"`)

| Field              | Type               | Nullable | Description                               |
| ------------------ | ------------------ | -------- | ----------------------------------------- |
| `id`               | `string`           | ❌        | Unique ad ID                              |
| `title`            | `string`           | ❌        | Ad headline                               |
| `description`      | `string`           | ✅        | Ad body text                              |
| `background_image` | `string \| null`   | ✅        | Full URL of background image              |
| `bancada_id`       | `string`           | ❌        | Linked bancada ID                         |
| `discount`         | `DiscountInfo`     | ✅        | Discount object (see Ads docs)            |
| `is_active`        | `boolean`          | ❌        | Always `true` in feed (filtered server-side) |
| `created_at`       | `datetime`         | ✅        | Creation timestamp                        |
| `updated_at`       | `datetime`         | ✅        | Last update timestamp                     |

### DiscountInfo (nested in Ad)

| Field    | Type                        | Default        | Description                     |
| -------- | --------------------------- | -------------- | ------------------------------- |
| `enable` | `boolean`                   | `false`        | Whether discount is active      |
| `type`   | `"percentage"` \| `"fixed"` | `"percentage"` | Discount method                 |
| `value`  | `number`                    | `0`            | Amount (% or fixed Kz)         |
| `label`  | `string`                    | `""`           | Display label (e.g. "15% OFF") |

---

## Endpoints

### 1. Mobile Feed (Primary — for App)

```
GET /api/v1/feed/mobile
```

**Auth:** Optional Bearer token (enables personalization)

**Query Parameters:**

| Param         | Type     | Default | Description                                   |
| ------------- | -------- | ------- | --------------------------------------------- |
| `page`        | `int`    | `1`     | Page number (1-based)                         |
| `size`        | `int`    | `20`    | Items per page (max `100`)                    |
| `category_id` | `string` | —       | Filter products by category                   |

#### Interleave Pattern

The feed returns **6 PRODUCTS followed by 1 AD**:

```
Slot 0-5: PRODUCTS
Slot 6:   AD[0]
Slot 7-12: PRODUCTS
Slot 13:  AD[1]
...
```

> **Key behaviours:**
> - Both product and ad pools are **shuffled on every request** → no two page loads are identical
> - When the ad pool is smaller than the product pool, ads **cycle** (round-robin) to fill the ad slots
> - If there are **zero active ads**, only products are returned
> - The `total` in pagination reflects the final interleaved count (products + inserted ads)

**Response:** `200 OK`

```json
{
  "items": [
    {
      "type": "PRODUCT",
      "data": {
        "id": "prod_abc123",
        "nome": "Camiseta Premium",
        "preco": 3500,
        "modo_venda": "imediata",
        "status": "available",
        "media": [
          "https://cdn.realezaoral.net/file/pracadigital/product_img1.jpg"
        ],
        "bancada_id": {
          "id": "bancada_xyz",
          "name": "Loja Fashion",
          "slug": "loja-fashion",
          "logo": "https://cdn.realezaoral.net/file/pracadigital/logo.jpg"
        },
        "discount": null,
        "rating_avg": 4.5,
        "rating_count": 23,
        "sales_count": 89,
        "score": 150,
        "created_at": "2026-05-20T10:00:00Z",
        "updated_at": "2026-05-21T08:30:00Z"
      }
    },
    {
      "type": "AD",
      "data": {
        "id": "ad_def456",
        "title": "Promoção de Verão",
        "description": "Aproveite os descontos especiais de verão!",
        "background_image": "https://cdn.realezaoral.net/file/pracadigital/bancada_698c9c560366028a14f88bf9_logo_1776879090.jpg",
        "bancada_id": "bancada_xyz",
        "discount": {
          "enable": true,
          "type": "percentage",
          "value": 15,
          "label": "15% OFF"
        },
        "is_active": true,
        "created_at": "2026-05-19T14:00:00Z",
        "updated_at": "2026-05-19T14:00:00Z"
      }
    }
  ],
  "pagination": {
    "total": 40,
    "page": 1,
    "size": 20,
    "has_more": true
  }
}
```

---

### 2. Discovery Feed (Web)

```
GET /api/v1/feed/
```

**Auth:** Optional Bearer token (enables personalization boosting)

**Query Parameters:**

| Param         | Type     | Default | Description                                 |
| ------------- | -------- | ------- | ------------------------------------------- |
| `page`        | `int`    | `1`     | Page number (1-based)                       |
| `size`        | `int`    | `10`    | Items per page (max `50`)                   |
| `category_id` | `string` | —       | Filter by category                          |

**Item Types:** `"STORY_GROUP"` or `"PRODUCT"`

Each discovery feed item additionally includes:

| Field        | Type       | Description                              |
| ------------ | ---------- | ---------------------------------------- |
| `type`       | `string`   | `"STORY_GROUP"` \| `"PRODUCT"`           |
| `score`      | `number`   | Computed ranking score (with boosts)      |
| `created_at` | `datetime` | Most recent activity timestamp            |
| `bancada_id` | `string`   | Source bancada                            |
| `data`       | `object`   | Full story group or product object        |

**Scoring Algorithm:**

```
finalScore = baseScore × freshnessBoost × preferenceBoost
```

| Factor           | Condition                 | Boost  |
| ---------------- | ------------------------- | ------ |
| Freshness        | < 24 hours old            | ×1.5   |
| Freshness        | < 72 hours old            | ×1.2   |
| User Preference  | Per category weight       | ×(1 + weight/10) |
| Diversity Penalty| Same bancada seen ≥2×     | ×0.7   |

**Response:** `200 OK` — same pagination structure as mobile feed.

---

## TypeScript Interfaces

```typescript
// ─── Pagination ────────────────────────────────────────
interface FeedPagination {
  total: number;
  page: number;
  size: number;
  has_more: boolean;
}

// ─── Product ───────────────────────────────────────────
type ProductMode = 'imediata' | 'live_only' | 'lote' | 'encomenda';
type ProductStatus = 'available' | 'out_of_stock' | 'paused' | 'deleted';

interface BancadaPopulated {
  id: string;
  name: string;
  slug: string;
  logo: string | null;
  category_id?: string;
}

interface Product {
  id: string;
  bancada_id: string | BancadaPopulated; // populated in feed
  nome: string;
  preco: number;
  modo_venda: ProductMode;
  disponivel_ate: string | null;
  quantidade_lote: number | null;
  status: ProductStatus;
  score: number;
  descricao: string | null;
  media: string[];
  categoria_produto_id: string | null;
  percentagem_afiliacao: number;
  bancada_owner_id: string | null;
  parent_id: string | null;
  rating_avg: number;
  rating_count: number;
  sales_count: number;
  created_at: string;
  updated_at: string;
}

// ─── Ad ────────────────────────────────────────────────
interface DiscountInfo {
  enable: boolean;
  type: 'percentage' | 'fixed';
  value: number;
  label: string;
}

interface Ad {
  id: string;
  title: string;
  description: string;
  background_image: string | null;
  bancada_id: string;
  discount: DiscountInfo | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

// ─── Feed Items ────────────────────────────────────────
interface MobileFeedItemProduct {
  type: 'PRODUCT';
  data: Product;
}

interface MobileFeedItemAd {
  type: 'AD';
  data: Ad;
}

type MobileFeedItem = MobileFeedItemProduct | MobileFeedItemAd;

interface MobileFeedResponse {
  items: MobileFeedItem[];
  pagination: FeedPagination;
}

// ─── Discovery Feed ────────────────────────────────────
interface DiscoveryFeedItem {
  type: 'STORY_GROUP' | 'PRODUCT';
  score: number;
  created_at: string;
  bancada_id: string;
  data: any; // StoryGroup or Product
}

interface DiscoveryFeedResponse {
  items: DiscoveryFeedItem[];
  pagination: FeedPagination;
}
```

---

## Mobile Integration Patterns

### Feed Service

```typescript
const API_BASE = '/api/v1/feed';

export const feedApi = {
  /**
   * Fetch mobile feed with infinite scroll.
   * Returns interleaved PRODUCT/AD items.
   */
  getMobileFeed: async (params: {
    page?: number;
    size?: number;
    category_id?: string;
    token?: string;
  }): Promise<MobileFeedResponse> => {
    const query = new URLSearchParams();
    if (params.page) query.set('page', String(params.page));
    if (params.size) query.set('size', String(params.size));
    if (params.category_id) query.set('category_id', params.category_id);

    const headers: Record<string, string> = {};
    if (params.token) headers['Authorization'] = `Bearer ${params.token}`;

    const res = await fetch(`${API_BASE}/mobile?${query}`, { headers });
    return res.json();
  },

  /**
   * Fetch discovery feed (web/hybrid).
   */
  getDiscoveryFeed: async (params: {
    page?: number;
    size?: number;
    category_id?: string;
    token?: string;
  }): Promise<DiscoveryFeedResponse> => {
    const query = new URLSearchParams();
    if (params.page) query.set('page', String(params.page));
    if (params.size) query.set('size', String(params.size));
    if (params.category_id) query.set('category_id', params.category_id);

    const headers: Record<string, string> = {};
    if (params.token) headers['Authorization'] = `Bearer ${params.token}`;

    const res = await fetch(`${API_BASE}/?${query}`, { headers });
    return res.json();
  },
};
```

### Rendering Logic (React Native / Flutter pattern)

```typescript
function renderFeedItem(item: MobileFeedItem) {
  switch (item.type) {
    case 'PRODUCT':
      return renderProductCard(item.data);
    case 'AD':
      return renderAdBanner(item.data);
  }
}

function renderProductCard(product: Product) {
  const bancada = typeof product.bancada_id === 'object'
    ? product.bancada_id
    : null;

  return {
    name: product.nome,
    price: product.preco,
    image: product.media[0] ?? null,
    rating: product.rating_avg,
    ratingCount: product.rating_count,
    storeName: bancada?.name ?? 'Loja',
    storeLogo: bancada?.logo ?? null,
  };
}

function renderAdBanner(ad: Ad) {
  return {
    title: ad.title,
    description: ad.description,
    backgroundImage: ad.background_image,
    discountBadge: formatDiscount(ad.discount),
  };
}

function formatDiscount(discount: DiscountInfo | null): string | null {
  if (!discount?.enable) return null;
  if (discount.label) return discount.label;
  return discount.type === 'percentage'
    ? `${discount.value}% OFF`
    : `${discount.value} Kz OFF`;
}
```

### Infinite Scroll Hook

```typescript
function useMobileFeed(categoryId?: string) {
  const [items, setItems] = useState<MobileFeedItem[]>([]);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const [loading, setLoading] = useState(false);

  const loadMore = async () => {
    if (loading || !hasMore) return;
    setLoading(true);

    const res = await feedApi.getMobileFeed({
      page,
      size: 20,
      category_id: categoryId,
    });

    setItems(prev => [...prev, ...res.items]);
    setHasMore(res.pagination.has_more);
    setPage(prev => prev + 1);
    setLoading(false);
  };

  // Reset on category change
  useEffect(() => {
    setItems([]);
    setPage(1);
    setHasMore(true);
  }, [categoryId]);

  return { items, loadMore, hasMore, loading };
}
```

---

## Important Notes

> [!NOTE]
> The `bancada_id` field on **Product** objects is **populated** in the feed response — it returns the full bancada object (name, slug, logo) instead of a raw ID string. Always check `typeof bancada_id` before accessing nested properties.

> [!WARNING]
> Both pools (products & ads) are **shuffled per request**. Pagination still works correctly because the full interleaved array is built first, then sliced. However, if the underlying data changes between page loads (new products/ads added), some items may shift or repeat. Use a "load more" pattern rather than traditional page numbers for the best UX.

> [!TIP]
> For **category filtering**, pass `category_id` to filter products by their `categoria_produto_id`. Ads are **not** filtered by category — they always come from the full active ads pool.
