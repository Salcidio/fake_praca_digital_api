# 🛠️ Frontend Integration Guide — Área de Managers
**Praça Digital API** · Painel Administrativo

---

## Autenticação (Manager)

Os Managers usam um fluxo de login separado. O token retornado tem `user_type: "manager"`.

### `POST /managers/auth/login`
**Body (form-data):**
```
username: "admin@email.com"
password: "senha_admin"
```

**Response `200`:**
```json
{
  "id": "mgr_123",
  "nome": "Admin",
  "email": "admin@email.com",
  "cargo_id": { ... },
  "access_token": "eyJ...",
  "refresh_token": "eyJ..."
}
```

---

## 1. Gestão de Carregamentos (Top-Ups)

As ações aqui referem-se aos carregamentos feitos via **Transferência Bancária** (que exigem revisão manual).

### `GET /wallets/admin/topups` ⭐ NOVO
Lista todos os pedidos de carregamento **pendentes** de aprovação.

**Response `200`:**
```json
[
  {
    "id": "top_xyz",
    "user_id": "usr_abc",
    "valor": 50000,
    "metodo": "bank_transfer",
    "referencia": "TRF-999",
    "comprovativo_url": "https://storage...",
    "status": "pending",
    "created_at": "2026-03-03T14:00:00Z"
  }
]
```

---

### `POST /wallets/admin/topups/{id}/approve` ⭐ NOVO
Aprova o carregamento. O saldo é creditado na conta do utilizador e um email é enviado.

**Body JSON:**
```json
{
  "notas_admin": "Comprovativo validado. Valor creditado."
}
```

**Response `200`:** Pedido com status `approved`.

---

### `POST /wallets/admin/topups/{id}/reject` ⭐ NOVO
Rejeita o carregamento. O utilizador recebe um email com a nota de rejeição.

**Body JSON:**
```json
{
  "notas_admin": "Comprovativo ilegível. Por favor reenvie."
}
```

**Response `200`:** Pedido com status `rejected`.

---

## 2. Monitorização de Carteiras

### `GET /wallets/bancada/{bancada_id}`
Ver saldo detalhado de qualquer bancada (se o manager tiver permissão).

### `GET /wallets/bancada/{bancada_id}/transactions`
Ver histórico completo de transações (vendas / comissões) de uma bancada.

---

## 3. Monitorização de Compras e Bancadas ⭐ NOVO

### `GET /orders/all`
Lista todos os pedidos realizados na plataforma. Útil para visão geral de vendas.
- **Populate**: Retorna objetos de Usuário e Produtos populados.

---

### `GET /bancadas/admin/unverified`
Lista as novas bancadas que ainda não foram verificadas/aprovadas.

### `PATCH /bancadas/{id}/verify`
Aprova ou desaprova uma bancada.
- **Query Param**: `is_verified=true` (default) ou `false`.

---

## 4. Métricas de Bancada (Audit)

### `GET /bancadas/{id}/metrics`
Acessa o desempenho detalhado de faturamento, visitas e produtos de qualquer bancada.

---

## Fluxo de Trabalho do Manager (E-commerce)

1. **Aprovação de Bancadas**: O manager verifica se a nova bancada (em `/bancadas/admin/unverified`) tem dados coerentes e cliva em "Aprovar".
2. **Revisão de Vendas**: Acompanha o volume global em `/orders/all` e garante que as entregas estão sendo processadas via monitoramento de `Deliveries`.

---

## 5. Gestão de Categorias e Páginas
