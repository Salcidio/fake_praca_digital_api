# 📘 Frontend Integration Guide — Área do Utilizador

**Praça Digital API** · Base URL: `https://api.pracadgt.com/api/v1`

---

## Autenticação

Todos os endpoints protegidos requerem o header:

```
Authorization: Bearer <access_token>
```

O `access_token` é obtido no login e tem validade curta. Use o `refresh_token` para renovar.

---

## 1. Autenticação (Login / Signup)

### `POST /auth/login`

Login com email ou telefone.

**Body (form-data):**

```
username: "user@email.com"   ← email OU número de telefone
password: "suasenha123"
```

**Response `200`:**

```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer"
}
```

** Rate Limit (NOVO):**

Após **5 tentativas falhadas**, a conta fica bloqueada por **10 minutos**.

**Response `429` (bloqueado):**

```json
{
  "detail": "Conta temporariamente bloqueada devido a múltiplas tentativas incorretas. Tente novamente em 10 minuto(s)."
}
```

> **Frontend:** Mostrar mensagem de erro clara com o tempo restante. Desabilitar o botão de login.

---

### `POST /auth/refresh`

Renovar access token.

**Body JSON:**

```json
{ "refresh_token": "eyJ..." }
```

**Response `200`:** Novos tokens.

## 2. Seguir Bancadas (Follow)

### `POST /bancadas/{bancada_id}/follow`

Seguir uma bancada. Requer `Authorization`.

**Response `200`:**

```json
{ "status": "success", "message": "Agora você segue esta bancada." }
```

Se já seguir: `{ "status": "already_following" }`

---

### `DELETE /bancadas/{bancada_id}/unfollow`

Deixar de seguir. Requer `Authorization`.

**Response `200`:** `{ "status": "success" }`

---

### `GET /bancadas/{bancada_id}/is-following` ⭐ NOVO

Verificar se o utilizador segue a bancada. Requer `Authorization`.

**Response `200`:**

```json
{ "is_following": true }
```

> **Frontend:** Use para mostrar/esconder o botão "Seguir" vs "A seguir".

---

### `GET /bancadas/following/me`

Lista de bancadas que o utilizador segue. Requer `Authorization`.

```json
[
  {
    "bancada": {
      "id": "bnc_1",
      "name": "Moda Angola",
      "slug": "@modaangola",
      "logo": "..."
    },
    "followed_at": "2026-03-03T13:00:00Z"
  }
]
```

---

### `GET /bancadas/{bancada_id}/followers`

Lista de seguidores de uma bancada.

---

## 3. Repartilhar Produto (Afiliação)

### Como criar um produto disponível para afiliação

Ao criar ou atualizar um produto, passe `percentagem_afiliacao > 0`:

**`POST /products/`**

```json
{
  "nome": "Vestido Kassusse",
  "preco": 15000,
  "bancada_id": "bnc_abc",
  "member_id": "mem_xyz",
  "percentagem_afiliacao": 10,
  "descricao": "...",
  "modo_venda": "imediata"
}
```

> Se `percentagem_afiliacao = 0`, o produto **não está disponível** para afiliação.

---

### `POST /products/share` ⭐ NOVO

Repartilhar um produto para a sua bancada. Requer `Authorization` (OWNER ou ADMIN da bancada de destino).

**Body JSON:**

```json
{
  "bancada_id": "bnc_minha_bancada",
  "produto_id": "prod_original_abc"
}
```

**Response `201`:**

```json
{
  "id": "prod_novo_xyz",
  "nome": "Vestido Kassusse",
  "preco": 15000,
  "bancada_id": "bnc_minha_bancada",
  "bancada_owner_id": "bnc_original_abc",
  "percentagem_afiliacao": 10,
  ...
}
```

**Erros:**
| Código | Motivo |
|---|---|
| `400` | `percentagem_afiliacao = 0` — produto não disponível |
| `403` | Não é OWNER/ADMIN da bancada de destino |

---

### Como identificar produtos afiliados

Num produto da resposta:

- `bancada_owner_id == null` → **produto original** (da própria bancada)
- `bancada_owner_id != null` → **produto repartilhado** (afiliação)

---

## 4. Carteira do Utilizador

### `GET /wallets/me`

Retorna a carteira (cria automaticamente se não existir). Requer `Authorization`.

```json
{
  "id": "wal_abc",
  "user_id": "usr_xyz",
  "saldo": 25000.0,
  "is_active": true,
  "created_at": "2026-03-03T10:00:00Z"
}
```

---

### `GET /wallets/me/transactions?skip=0&limit=20`

Histórico de transações paginado. Requer `Authorization`.

```json
[
  {
    "id": "tx_001",
    "tipo": "credit",
    "valor": 5000.0,
    "saldo_antes": 20000.0,
    "saldo_depois": 25000.0,
    "descricao": "Carregamento via EMIS (ref: 123456789)",
    "created_at": "2026-03-03T12:00:00Z"
  }
]
```

**Tipos de transação:**
| `tipo` | Descrição |
|---|---|
| `credit` | Carregamento aprovado |
| `debit` | Pagamento / débito |
| `sale` | Receita de venda |
| `commission` | Comissão de afiliação |
| `refund` | Reembolso |

---

### `GET /wallets/me/topups`

Lista todos os pedidos de carregamento. Requer `Authorization`.

---

## 4.1 Carregar via EMIS Angola

**Fluxo:**

```
App → API → EMIS (automático quando o utilizador paga)
```

### Passo 1 — Pedir referência EMIS

**`POST /wallets/me/topup/emis`** · Requer `Authorization`

```json
{
  "metodo": "emis",
  "valor": 5000
}
```

**Response `201`:**

```json
{
  "id": "top_abc",
  "emis_referencia": "847392015",
  "valor": 5000,
  "status": "pending",
  "metodo": "emis"
}
```

### Passo 2 — Mostrar referência ao utilizador

O utilizador usa o número `emis_referencia` para pagar:

- ATM
- App bancária (BAI Direct, BPC Mobile, etc.)
- Multicaixa Express

### Passo 3 — Confirmação automática

Quando o pagamento é confirmado, a EMIS chama o servidor automaticamente e o saldo é creditado imediatamente. O utilizador recebe email de confirmação.

> **Frontend:** Pode fazer polling em `GET /wallets/me` a cada 10s ou usar WebSocket para atualizar o saldo em tempo real.

---

## 4.2 Carregar via Comprovativo Bancário

**Fluxo:**

```
App → Submeter pedido → Upload ficheiro → Manager aprova → Saldo creditado
```

### Passo 1 — Criar pedido

**`POST /wallets/me/topup/bank-transfer`** · Requer `Authorization`

```json
{
  "metodo": "bank_transfer",
  "valor": 50000,
  "referencia": "TRF123456"
}
```

**Response `201`:** `{ "id": "top_xyz", "status": "pending", ... }`

---

### Passo 2 — Upload do comprovativo

**`POST /wallets/me/topup/{topup_id}/comprovativo`** · Requer `Authorization`

```
Content-Type: multipart/form-data
file: <ficheiro JPEG, PNG ou PDF, max ~10MB>
```

**Response `200`:** `{ "comprovativo_url": "https://storage.../...", "status": "pending" }`

**Tipos aceites:** `image/jpeg`, `image/png`, `image/jpg`, `application/pdf`

---

### Passo 3 — Aguardar aprovação

O manager recebe email automático. Quando aprovar, o utilizador recebe email de confirmação e o saldo é atualizado.

**Estados possíveis:**
| `status` | Significado |
|---|---|
| `pending` | A aguardar análise |
| `approved` | Aprovado — saldo creditado |
| `rejected` | Rejeitado — ver `notas_admin` |

---

## 5. Carteira da Bancada

Apenas para utilizadores com role **OWNER** ou **ADMIN** na bancada.

### `GET /wallets/bancada/{bancada_id}`

Saldo da bancada. Requer `Authorization`.

```json
{
  "id": "bwal_abc",
  "bancada_id": "bnc_xyz",
  "saldo": 125000.0,
  "is_active": true
}
```

### `GET /wallets/bancada/{bancada_id}/transactions?skip=0&limit=20`

Histórico de transações da bancada.

---

## Códigos de Erro Globais

| Código | Significado                                |
| ------ | ------------------------------------------ |
| `401`  | Token inválido ou expirado — fazer refresh |
| `403`  | Sem permissão para este recurso            |
| `404`  | Recurso não encontrado                     |
| `400`  | Dados inválidos — ver campo `detail`       |
| `409`  | Conflito (ex: username já existe)          |
| `429`  | Rate limit — aguardar e tentar novamente   |
| `500`  | Erro interno do servidor                   |
