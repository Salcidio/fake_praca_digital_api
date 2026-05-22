# Documentação: Sistema de Afiliação e Notificações (Repartilhar)

Este guia detalha o funcionamento técnico da "repatilha" (afiliação) de produtos e como o frontend deve lidar com as notificações geradas.

---

## 1. O Fluxo de "Repartilhar" (Afiliação)

Quando uma bancada (Ex: Bancada B) deseja vender um produto de outra bancada (Ex: Bancada A), chamamos o endpoint de `share`.

- **Endpoint**: `POST /api/v1/products/share`
- **Body**:
  ```json
  {
    "bancada_id": "ID_DA_BANCADA_B_DESTINO",
    "produto_id": "ID_DO_PRODUTO_ORIGINAL"
  }
  ```
- **Regras**:
  - A bancada de destino deve ter o utilizador atual como OWNER ou ADMIN.
  - O produto original deve ter `percentagem_afiliacao > 0`.
  - O sistema cria uma cópia do produto na Bancada B, mantendo um vínculo via `parent_id`.

---

## 2. Notificações de Afiliação

Sempre que um produto é repartilhado, o **dono original** recebe uma notificação.

- **Tipo da Notificação**: `affiliation`
- **Payload Sugerido**:
  ```json
  {
    "type": "affiliation",
    "original_product_id": "...",
    "shared_product_id": "...",
    "target_bancada_id": "..."
  }
  ```
- **Ação no Front**: Mostrar um alerta de sucesso ao dono original ("Bancada X começou a promover o seu produto Y").

---

## 3. Visualização de Afiliados

O dono de um produto original pode ver todas as bancadas que estão a promover o seu produto.

- **Endpoint**: `GET /api/v1/products/{product_id}/affiliates`
- **Uso**: Dentro da página de "Gestão de Produto" do vendedor original.
- **Retorno**: 
  - Uma lista de `ProductResponse` contendo os produtos "clonados".
  - O frontend pode extrair o nome da bancada (`bancada_id.name`) para mostrar quem são os seus parceiros de venda.

---

## 4. Resumo de Tipos de Notificação para o Front

| Tipo | Gatilho | Payload Principal | Ação Front Esperada |
| :--- | :--- | :--- | :--- |
| `BANCADA_INVITE` | Convite para gerir bancada | `invitation_id` | Botões "Aceitar/Rejeitar" |
| `affiliation` | Alguém repartilhou seu produto | `original_product_id` | Alerta de novo parceiro |
| `sale` | Venda realizada (Checkout) | `order_id`, `delivery_id` | **ALERTA URGENTE**: Preparar entrega |
| `payment` | Saldo carregado/transferido | `wallet_id`, `valor` | Atualizar saldo na UI |

---

## 5. Exemplo de Payload de Notificação (Generizado)

As notificações agora suportam o campo `payload` (JSON). Utilize-o para criar links dinâmicos no frontend:

```javascript
// Exemplo de como tratar no front:
if (notificacao.type === 'sale') {
  irParaPaginaDeEntrega(notificacao.payload.delivery_id);
} else if (notificacao.type === 'BANCADA_INVITE') {
  mostrarModalConvite(notificacao.payload.invitation_id);
}
```
