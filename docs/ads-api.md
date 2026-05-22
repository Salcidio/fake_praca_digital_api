# Ads API — Frontend Integration Guide

> **Base URL:** `/api/v1/ads`
> **Auth:** Most write endpoints require a valid Bearer token (`Authorization: Bearer <token>`).

---

## Data Models

### AdResponse

| Field              | Type                | Nullable | Description                                      |
| ------------------ | ------------------- | -------- | ------------------------------------------------ |
| `id`               | `string`            | ❌        | Unique ad identifier                             |
| `title`            | `string`            | ❌        | Ad headline                                      |
| `description`      | `string`            | ✅        | Ad body copy (defaults to `""`)                  |
| `background_image` | `string \| null`    | ✅        | Full URL of the background image                 |
| `bancada_id`       | `string`            | ❌        | ID of the linked bancada                         |
| `bancada`          | `BancadaNested`     | ✅        | Populated bancada info (detail view only)        |
| `discount`         | `DiscountInfo`      | ✅        | Discount configuration object                    |
| `is_active`        | `boolean`           | ❌        | Whether the ad is currently active               |
| `created_at`       | `ISO 8601 datetime` | ✅        | Creation timestamp                               |
| `updated_at`       | `ISO 8601 datetime` | ✅        | Last update timestamp                            |

### DiscountInfo

| Field    | Type                          | Default        | Description                           |
| -------- | ----------------------------- | -------------- | ------------------------------------- |
| `enable` | `boolean`                     | `false`        | Whether the discount is active        |
| `type`   | `"percentage"` \| `"fixed"`   | `"percentage"` | Discount calculation method           |
| `value`  | `number`                      | `0`            | Discount amount (% or fixed Kz)      |
| `label`  | `string`                      | `""`           | Display label (e.g. "15% OFF")       |

### BancadaNested

| Field  | Type             | Description            |
| ------ | ---------------- | ---------------------- |
| `id`   | `string`         | Bancada ID             |
| `name` | `string`         | Bancada name           |
| `slug` | `string`         | URL-safe slug          |
| `logo` | `string \| null` | Logo URL               |

---

## Endpoints

### 1. List Ads

```
GET /api/v1/ads/
```

**Auth:** None required (public)

**Query Parameters:**

| Param        | Type      | Default | Description                            |
| ------------ | --------- | ------- | -------------------------------------- |
| `bancada_id` | `string`  | —       | Filter by bancada                      |
| `is_active`  | `boolean` | —       | Filter active/inactive ads             |
| `skip`       | `int`     | `0`     | Pagination offset                      |
| `limit`      | `int`     | `50`    | Page size (max items per request)      |

**Response:** `200 OK`

```json
{
  "items": [
    {
      "id": "ad_abc123",
      "title": "Promoção de Verão",
      "description": "Aproveite os descontos especiais...",
      "background_image": "https://cdn.realezaoral.net/file/pracadigital/...",
      "bancada_id": "bancada_xyz789",
      "discount": {
        "enable": true,
        "type": "percentage",
        "value": 15,
        "label": "15% OFF"
      },
      "is_active": true,
      "created_at": "2026-05-22T10:30:00Z",
      "updated_at": "2026-05-22T10:30:00Z"
    }
  ],
  "total": 20,
  "skip": 0,
  "limit": 50,
  "has_more": false
}
```

**Frontend Usage:**

```typescript
// Fetch all active ads
const res = await fetch('/api/v1/ads/?is_active=true');
const data: AdListResponse = await res.json();

// Fetch ads for a specific bancada
const res = await fetch(`/api/v1/ads/?bancada_id=${bancadaId}`);

// Paginated fetch
const res = await fetch('/api/v1/ads/?skip=0&limit=10');
```

---

### 2. Get Ad Detail

```
GET /api/v1/ads/{ad_id}
```

**Auth:** None required (public)

**Response:** `200 OK` → single `AdResponse`

```json
{
  "id": "ad_abc123",
  "title": "Promoção de Verão",
  "description": "Aproveite os descontos especiais de verão!",
  "background_image": "https://cdn.realezaoral.net/file/pracadigital/...",
  "bancada_id": "bancada_xyz789",
  "bancada": {
    "id": "bancada_xyz789",
    "name": "Loja Exemplo",
    "slug": "loja-exemplo",
    "logo": "https://cdn.example.com/logo.jpg"
  },
  "discount": {
    "enable": true,
    "type": "percentage",
    "value": 15,
    "label": "15% OFF"
  },
  "is_active": true,
  "created_at": "2026-05-22T10:30:00Z",
  "updated_at": "2026-05-22T10:30:00Z"
}
```

**Errors:**

| Status | Body                                        |
| ------ | ------------------------------------------- |
| `404`  | `{ "detail": "Anúncio não encontrado." }`   |

---

### 3. Create Ad

```
POST /api/v1/ads/
```

**Auth:** Required — user must be **OWNER** or **ADMIN** of the target bancada.

**Request Body:**

```json
{
  "title": "Nova Promoção",
  "description": "Descrição do anúncio",
  "bancada_id": "bancada_xyz789",
  "discount": {
    "enable": true,
    "type": "percentage",
    "value": 10,
    "label": "10% OFF"
  }
}
```

| Field        | Type           | Required | Notes                               |
| ------------ | -------------- | -------- | ----------------------------------- |
| `title`      | `string`       | ✅        | Ad headline                        |
| `description`| `string`       | ❌        | Defaults to `""`                   |
| `bancada_id` | `string`       | ✅        | Must reference an existing bancada |
| `discount`   | `DiscountInfo` | ❌        | Defaults to disabled discount      |

**Response:** `201 Created` → `AdResponse`

**Errors:**

| Status | Cause                                       |
| ------ | ------------------------------------------- |
| `403`  | User is not OWNER/ADMIN of the bancada      |
| `422`  | Validation error (missing title, bad type)  |

---

### 4. Update Ad

```
PATCH /api/v1/ads/{ad_id}
```

**Auth:** Required — OWNER/ADMIN of the ad's bancada.

**Request Body** (all fields optional):

```json
{
  "title": "Título Atualizado",
  "description": "Nova descrição",
  "discount": {
    "enable": false,
    "type": "percentage",
    "value": 0,
    "label": ""
  },
  "is_active": false
}
```

| Field        | Type           | Notes                            |
| ------------ | -------------- | -------------------------------- |
| `title`      | `string`       | New title                        |
| `description`| `string`       | New description                  |
| `discount`   | `DiscountInfo` | Replace entire discount object   |
| `is_active`  | `boolean`      | Toggle ad visibility             |

**Response:** `200 OK` → updated `AdResponse`

**Errors:**

| Status | Cause                                       |
| ------ | ------------------------------------------- |
| `403`  | Not OWNER/ADMIN                             |
| `404`  | Ad not found                                |
| `500`  | Internal update failure                     |

---

### 5. Delete Ad

```
DELETE /api/v1/ads/{ad_id}
```

**Auth:** Required — OWNER/ADMIN of the ad's bancada.

**Response:** `204 No Content`

**Errors:**

| Status | Cause                                       |
| ------ | ------------------------------------------- |
| `403`  | Not OWNER/ADMIN                             |
| `404`  | Ad not found                                |

---

### 6. Upload Background Image

```
POST /api/v1/ads/{ad_id}/background-image
```

**Auth:** Required — OWNER/ADMIN of the ad's bancada.

**Request:** `multipart/form-data`

| Field  | Type   | Notes                           |
| ------ | ------ | ------------------------------- |
| `file` | `File` | Image file (max 10 MB, JPEG optimized) |

**Response:** `200 OK` → updated `AdResponse` with new `background_image` URL

**Errors:**

| Status | Cause                                       |
| ------ | ------------------------------------------- |
| `400`  | Invalid image / too large                   |
| `403`  | Not OWNER/ADMIN                             |
| `404`  | Ad not found                                |
| `500`  | Upload failure                              |

**Frontend Usage:**

```typescript
const formData = new FormData();
formData.append('file', imageFile);

const res = await fetch(`/api/v1/ads/${adId}/background-image`, {
  method: 'POST',
  headers: { 'Authorization': `Bearer ${token}` },
  body: formData,
});
```

---

## Frontend Integration Patterns

### TypeScript Interfaces

```typescript
interface DiscountInfo {
  enable: boolean;
  type: 'percentage' | 'fixed';
  value: number;
  label: string;
}

interface BancadaNested {
  id: string;
  name: string;
  slug: string;
  logo: string | null;
}

interface Ad {
  id: string;
  title: string;
  description: string;
  background_image: string | null;
  bancada_id: string;
  bancada?: BancadaNested;
  discount: DiscountInfo | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

interface AdListResponse {
  items: Ad[];
  total: number;
  skip: number;
  limit: number;
  has_more: boolean;
}

interface AdCreate {
  title: string;
  description?: string;
  bancada_id: string;
  discount?: DiscountInfo;
}

interface AdUpdate {
  title?: string;
  description?: string;
  discount?: DiscountInfo;
  is_active?: boolean;
}
```

### API Service Example

```typescript
const API_BASE = '/api/v1/ads';

export const adsApi = {
  list: (params?: {
    bancada_id?: string;
    is_active?: boolean;
    skip?: number;
    limit?: number;
  }): Promise<AdListResponse> => {
    const query = new URLSearchParams();
    if (params?.bancada_id) query.set('bancada_id', params.bancada_id);
    if (params?.is_active !== undefined) query.set('is_active', String(params.is_active));
    if (params?.skip !== undefined) query.set('skip', String(params.skip));
    if (params?.limit !== undefined) query.set('limit', String(params.limit));
    return fetch(`${API_BASE}/?${query}`).then(r => r.json());
  },

  getById: (adId: string): Promise<Ad> =>
    fetch(`${API_BASE}/${adId}`).then(r => r.json()),

  create: (data: AdCreate, token: string): Promise<Ad> =>
    fetch(`${API_BASE}/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
      body: JSON.stringify(data),
    }).then(r => r.json()),

  update: (adId: string, data: AdUpdate, token: string): Promise<Ad> =>
    fetch(`${API_BASE}/${adId}`, {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
      body: JSON.stringify(data),
    }).then(r => r.json()),

  delete: (adId: string, token: string): Promise<void> =>
    fetch(`${API_BASE}/${adId}`, {
      method: 'DELETE',
      headers: { 'Authorization': `Bearer ${token}` },
    }).then(() => undefined),

  uploadImage: (adId: string, file: File, token: string): Promise<Ad> => {
    const form = new FormData();
    form.append('file', file);
    return fetch(`${API_BASE}/${adId}/background-image`, {
      method: 'POST',
      headers: { 'Authorization': `Bearer ${token}` },
      body: form,
    }).then(r => r.json());
  },
};
```

### Rendering Discount Badges

```typescript
function formatDiscount(discount: DiscountInfo | null): string | null {
  if (!discount?.enable) return null;
  if (discount.label) return discount.label;
  if (discount.type === 'percentage') return `${discount.value}% OFF`;
  return `${discount.value} Kz OFF`;
}
```

---

## Seed Data (Test)

Run the seed script to insert 20 test ads:

```bash
cd /path/to/pracadigital-api-main
python scripts/seed_ads.py
```

This inserts 20 ads using the test image:
```
https://cdn.realezaoral.net/file/pracadigital/bancada_698c9c560366028a14f88bf9_logo_1776879090.jpg
```

> **Note:** The seed uses fake `bancada_id` values. Replace `FAKE_BANCADA_IDS` in the script with real bancada IDs from your database for proper foreign key relations.
