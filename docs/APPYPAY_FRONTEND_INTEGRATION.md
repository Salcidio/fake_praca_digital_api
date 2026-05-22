# 💳 Guia de Integração AppyPay (Front-end/Mobile)

Este guia descreve os passos e métodos necessários para integrar o sistema de carregamentos de carteira (Top-Up) via **AppyPay** em aplicações Flutter ou outros consumidores front-end.

---

## 🔄 Fluxo de Pagamento

```mermaid
sequenceDiagram
    participant App as Flutter App
    participant API as Backend (Praca Digital)
    participant AP as AppyPay Gateway

    App->>API: GET /v1/appypay/payment-methods
    API-->>App: Lista de métodos (Ex: MULTICAIXA, MCX_REFERENCE)

    Note over App: Usuário escolhe método e valor

    App->>API: POST /v1/appypay/topup { valor, payment_method }
    API->>AP: Cria Cobrança (Charge)
    AP-->>API: Retorna chargeId
    API-->>App: 201 Created (TopUpRequest Object)

    Note over App: App processa pagamento localmente<br/>ou aguarda Webhook

    AP->>API: POST /webhook (Payment Update)
    API->>API: Credita Saldo na Carteira
    API->>App: Push Notification: "Saldo Creditado!"
```

---

## 🛠️ Endpoints de Integração

### 1. Listar Métodos de Pagamento

Retorna os métodos de pagamento ativos que a AppyPay suporta e que estão configurados no sistema.

- **Endpoint**: `/v1/appypay/payment-methods`
- **Método**: `GET`
- **Autenticação**: Requer `Bearer Token` (Utilizador comum).

#### Resposta (200 OK)

```json
[
  {
    "id": "645...abc",
    "titulo": "Referência Multicaixa",
    "payment_key": "MCX_REFERENCE",
    "logo_url": "https://cdn.exemplo.com/mcx_logo.png",
    "is_active": true,
    "created_at": "2024-01-01T10:00:00Z",
    "updated_at": "2024-01-01T10:00:00Z"
  },
  {
    "titulo": "Appy Pocket",
    "payment_key": "APP_POCKET",
    "logo_url": "https://cdn.exemplo.com/appy_logo.png",
    ...
  }
]
```

> [!TIP]
> Use o campo `payment_key` para enviar no próximo passo de criação de top-up.

---

### 2. Iniciar Carregamento (Top-Up)

Inicia o processo de cobrança. O backend comunica com a AppyPay e retorna os dados da transação.

- **Endpoint**: `/v1/appypay/topup`
- **Método**: `POST`
- **Autenticação**: Requer `Bearer Token`.

#### Request Body

| Campo            | Tipo     | Descrição                                    |
| :--------------- | :------- | :------------------------------------------- |
| `valor`          | `float`  | Valor em AOA (Ex: 5000.0)                    |
| `payment_method` | `string` | A `payment_key` obtida no endpoint anterior. |

```json
{
  "valor": 2500.0,
  "payment_method": "MCX_REFERENCE"
}
```

#### Resposta (201 Created)

Retorna um objeto `TopUpRequest`. O campo `referencia` é o ID interno gerado, e o `appypay_id` é o ID retornado pelo gateway.

```json
{
  "id": "req_123...",
  "user_id": "user_456...",
  "wallet_id": "wallet_789...",
  "metodo": "appypay",
  "valor": 2500.0,
  "referencia": "TOPUP-1715616551-user45",
  "status": "pending",
  "created_at": "2024-05-13T16:00:00Z",
  "updated_at": "2024-05-13T16:00:00Z"
}
```

---

## 🔔 Confirmação do Pagamento

A aplicação **não precisa** chamar nenhum endpoint para confirmar o pagamento.

1.  A **AppyPay** envia uma notificação (Webhook) diretamente para o nosso servidor.
2.  O backend valida a transação e **credita o saldo automaticamente**.
3.  O utilizador recebe uma **Notificação In-App** assim que o saldo estiver disponível.

> [!IMPORTANT]
> **Polonês (Polling):** Se o seu App precisar de feedback imediato sem aguardar o Push, você pode implementar um polling no endpoint de transações da carteira do utilizador: `GET /v1/wallets/me/transactions`.

---

## 📱 Dicas para Flutter (Riverpod)

Para uma integração limpa, defina um provider para buscar os métodos:

```dart
final paymentMethodsProvider = FutureProvider<List<PaymentMethod>>((ref) async {
  final response = await dio.get('/v1/appypay/payment-methods');
  return (response.data as List).map((e) => PaymentMethod.fromJson(e)).toList();
});
```

E um método no seu `WalletNotifier` para processar o Top-Up:

```dart
Future<void> initiateTopUp(double amount, String methodKey) async {
  state = const AsyncValue.loading();
  try {
    final result = await dio.post('/v1/appypay/topup', data: {
      'valor': amount,
      'payment_method': methodKey,
    });
    // Se for referência MCX, mostre ao usuário.
    // Se for cartão, aguarde o webhook.
  } catch (e, st) {
    state = AsyncValue.error(e, st);
  }
}
```

---

## Códigos de Erro Comuns

| Código | Descrição                                | Sugestão de Tratamento                                   |
| :----- | :--------------------------------------- | :------------------------------------------------------- |
| `400`  | Método de pagamento inválido ou inativo. | Refaça a chamada de listagem de métodos.                 |
| `401`  | Token expirado ou inválido.              | Redirecione para o Login.                                |
| `500`  | Falha na comunicação com AppyPay.        | Mostre mensagem: "Serviço temporariamente indisponível". |

---

**Documentação Gerada Automaticamente** - 2026
