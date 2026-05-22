# Documentacao de Integracao: Carregamentos AppyPay

Esta documentacao descreve como integrar o sistema de carregamentos de carteira utilizando a AppyPay e os novos Metodos de Pagamento configuraveis.

## 0. Autenticacao (OAuth2 - Automatica)

O backend autentica-se automaticamente na AppyPay usando **client_credentials**.
Nao e necessaria nenhuma acao manual — o token e obtido e renovado automaticamente.

**Variaveis necessarias no `.env`:**
```
APPY_PAY_CLIENT_ID=<client_id>
APPY_PAY_SECRET_KEY=<client_secret>
```

**Fluxo interno:**
1. Antes de criar uma cobranca, o sistema chama `POST /token` com `grant_type=client_credentials`
2. Recebe o `access_token` e guarda em memoria com o tempo de expiracao
3. Renova automaticamente quando o token expira

## 1. Fluxo de Carregamento (Top-Up)

O fluxo para um utilizador carregar a sua carteira via AppyPay e o seguinte:

1.  **Listar Metodos Disponiveis**:
    *   **Endpoint**: `GET /v1/appypay/payment-methods`
    *   **Descricao**: Retorna a lista de metodos configurados pelo admin (ex: MULTICAIXA, APP_POCKET).

2.  **Iniciar Carregamento**:
    *   **Endpoint**: `POST /v1/appypay/topup`
    *   **Corpo**: `{"valor": 5000, "payment_method": "MULTICAIXA"}`
    *   **Descricao**: O campo `payment_method` deve corresponder a uma `payment_key` valida e ativa na tabela de metodos.
    *   **Resposta**: Retorna o `merchantTransactionId` e os detalhes da cobranca criada na AppyPay.

3.  **Confirmacao (Webhook)**:
    *   A AppyPay enviara um POST para `/v1/appypay/webhook` com o status do pagamento.
    *   O sistema processa a confirmacao e credita o saldo automaticamente na carteira do utilizador.

## 2. Gestao de Metodos de Pagamento (Admin)

Os administradores (Managers) podem gerir os metodos visiveis na aplicacao.

*   **Criar Metodo**: `POST /v1/appypay/admin/payment-methods`
    *   `titulo`: Nome visivel (ex: "Multicaixa")
    *   `payment_key`: Chave tecnica / ID usado na AppyPay (ex: "paymentMethod_53c70da3...")
    *   `logo_url`: URL do icone do metodo.
*   **Remover/Desativar**: `DELETE /v1/appypay/admin/payment-methods/{id}`

## 3. Webhook AppyPay

O endpoint do webhook e: `https://api.pracadgt.com/api/v1/appypay/webhook`

O payload esperado deve conter:
*   `merchantTransactionId`: A referencia interna enviada no momento do top-up.
*   `status`: O estado do pagamento (`success`, `completed`, `paid`).

## 4. Configuracao (.env)

```env
APPY_PAY_CLIENT_ID=7c351c92-8ee7-4944-b424-4224715e0041
APPY_PAY_SECRET_KEY=BtV8Q~Jo64L~O-.yrSCEYn4Oe8rSv0~0AcZFTa4i
APPY_PAY_API_URL=https://gwy-api-tst.appypay.co.ao/v1
```
