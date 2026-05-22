# API — Repartilha de Produtos (Sistema de Afiliação)

> **Endpoint:** `POST /api/v1/products/share`  
> **Autenticação:** Requerida (Bearer Token)  
> **Permissão:** OWNER ou ADMIN da bancada de destino

---

## 📖 Conceito

O sistema de afiliação permite que uma bancada **promova produtos de outra bancada** no seu próprio catálogo. Funciona assim:

```
Bancada A (dona do produto)
    └── produto original: "Ténis Nike Air" (percentagem_afiliacao: 15%)

Bancada B (quer promover o produto)
    └── POST /api/v1/products/share
    └── produto clonado aparece no catálogo da Bancada B
    └── quando vendido, 15% vai para a Bancada B, o resto para a Bancada A
```

> **Regra de negócio:** Só é possível repartilhar produtos cujo `percentagem_afiliacao > 0`. Se o dono do produto não tiver definido uma percentagem de afiliação, o endpoint rejeita a operação.

---

## 📤 Request

**URL:**

```
POST /api/v1/products/share
```

**Headers:**

```
Authorization: Bearer {token}
Content-Type: application/json
```

**Body:**

```json
{
  "bancada_id": "698b75c0feda32e173359a8e",
  "produto_id": "698b76aafeda32e173359b01"
}
```

| Campo        | Tipo   | Obrigatório | Descrição                                                  |
| ------------ | ------ | ----------- | ---------------------------------------------------------- |
| `bancada_id` | string | ✅          | ID da bancada de **destino** (onde o produto vai aparecer) |
| `produto_id` | string | ✅          | ID do produto original que se quer repartilhar             |

---

## 📥 Respostas

### ✅ 201 — Produto repartilhado com sucesso

```json
{
  "id": "698b99ccfeda32e173359c44",
  "bancada_id": "698b75c0feda32e173359a8e",
  "member_id": "698b80a0feda32e173359b55",
  "nome": "Ténis Nike Air",
  "preco": 12500.0,
  "modo_venda": "imediata",
  "status": "available",
  "descricao": "Ténis desportivo original importado",
  "media": ["https://cdn.pracadigital.ao/products/tenis-nike-1.jpg"],
  "percentagem_afiliacao": 15.0,
  "bancada_owner_id": "698a10b0feda32e173359a01",
  "parent_id": "698b76aafeda32e173359b01",
  "quantidade_lote": 0,
  "disponivel_ate": null,
  "created_at": "2026-03-13T14:21:00"
}
```

| Campo                   | Descrição                                                |
| ----------------------- | -------------------------------------------------------- |
| `id`                    | ID do produto clonado (novo, pertence à bancada destino) |
| `bancada_id`            | ID da bancada de destino (onde o produto está promovido) |
| `member_id`             | ID do membro da bancada destino que fez o share          |
| `bancada_owner_id`      | ID da bancada **original** (dona do produto)             |
| `parent_id`             | ID do produto original de onde foi copiado               |
| `percentagem_afiliacao` | % que fica para a bancada afiliada em cada venda         |

---

### ❌ 400 — Produto não disponível para afiliação

```json
{
  "detail": "Este produto não está disponível para afiliação (percentagem_afiliacao = 0)."
}
```

**Quando acontece:** O dono do produto não configurou uma percentagem de afiliação.

---

### ❌ 403 — Sem permissão

```json
{
  "detail": "Apenas OWNER ou ADMIN da bancada podem repartilhar produtos."
}
```

**Quando acontece:** O utilizador autenticado não é OWNER nem ADMIN da `bancada_id` de destino.

---

### ❌ 403 — Membro não encontrado

```json
{
  "detail": "Membro não encontrado na bancada."
}
```

**Quando acontece:** Estado inconsistente — o utilizador tem role mas não tem registo BancadaMember. Raro.

---

### ❌ 404 — Produto não encontrado

```json
{
  "detail": "Produto não encontrado."
}
```

---

## 💻 Exemplos de Implementação (Frontend)

### TypeScript / React

```typescript
interface ShareProductPayload {
  bancada_id: string;
  produto_id: string;
}

interface ProductResponse {
  id: string;
  bancada_id: string;
  member_id: string;
  nome: string;
  preco: number;
  modo_venda: "imediata" | "live_only" | "lote" | "encomenda";
  status: "available" | "out_of_stock" | "paused" | "deleted";
  descricao: string | null;
  media: string[];
  percentagem_afiliacao: number;
  bancada_owner_id: string | null; // bancada dona original
  parent_id: string | null; // produto original
  quantidade_lote: number | null;
  disponivel_ate: string | null;
  created_at: string | null;
  updated_at: string | null;
}

async function shareProduct(
  payload: ShareProductPayload,
  token: string,
): Promise<ProductResponse> {
  const response = await fetch("/api/v1/products/share", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail ?? "Erro ao repartilhar produto.");
  }

  return response.json();
}
```

### Exemplo de uso com tratamento de erros

```typescript
async function handleShareProduct(produtoId: string, bancadaId: string) {
  try {
    const sharedProduct = await shareProduct(
      { produto_id: produtoId, bancada_id: bancadaId },
      userToken,
    );

    console.log("Produto repartilhado:", sharedProduct.id);
    console.log(
      "Percentagem afiliação:",
      sharedProduct.percentagem_afiliacao + "%",
    );
    showSuccessToast("Produto adicionado ao seu catálogo!");
  } catch (err: any) {
    if (err.message.includes("percentagem_afiliacao = 0")) {
      showErrorToast("Este produto não aceita afiliados.");
    } else if (err.message.includes("permissão")) {
      showErrorToast("Não tens permissão nesta bancada.");
    } else {
      showErrorToast(err.message);
    }
  }
}
```

---

## 🔍 Como identificar produtos afiliados no frontend

Ao listar produtos de uma bancada (`GET /api/v1/products/bancada/{bancada_id}`), verifica:

```typescript
function isAffiliated(product: ProductResponse): boolean {
  return product.parent_id !== null && product.bancada_owner_id !== null;
}

function getBadgeLabel(product: ProductResponse): string {
  if (isAffiliated(product)) {
    return `Afiliado · ${product.percentagem_afiliacao}%`;
  }
  return "Produto Próprio";
}
```

---

## 🔗 Endpoint Relacionado — Listar Afiliados de um Produto

```
GET /api/v1/products/{product_id}/affiliates
```

Retorna todos os produtos clonados (afiliados) de um produto original. Útil para o dono ver quem está a promover o seu produto.

```json
[
  {
    "id": "698b99ccfeda32e173359c44",
    "bancada_id": "698b75c0feda32e173359a8e",
    "parent_id": "698b76aafeda32e173359b01",
    "bancada_owner_id": "698a10b0feda32e173359a01",
    ...
  }
]
```

---

## Regras de Negócio Resumidas

| Regra                  | Detalhe                                                           |
| ---------------------- | ----------------------------------------------------------------- |
| Permissão              | Só OWNER ou ADMIN da bancada destino                              |
| Produto com afiliação  | `percentagem_afiliacao > 0` obrigatório                           |
| Produto clonado        | Cópia independente, não afecta o original                         |
| Rastreamento           | `parent_id` liga à origem, `bancada_owner_id` liga à bancada dona |
| Notificação automática | O dono do produto original é notificado ao ser afiliado           |
