# Guia de Integração Frontend - E-commerce e Gestão de Bancadas

Este documento descreve os novos endpoints e fluxos de integração para as funcionalidades de Wishlist, Carrinho Sincronizado, Gestão de Membros (Convites), Afiliados e Checkout.

---

## 1. Lista de Desejos (Wishlist)

Permite ao utilizador guardar produtos para ver mais tarde.

- **Adicionar à Wishlist**: `POST /api/v1/wishlist/`
  - **Body**: `{ "product_id": "string" }`
- **Listar Wishlist**: `GET /api/v1/wishlist/`
  - **Retorno**: Lista de itens com o objeto `product` populado.
- **Remover da Wishlist**: `DELETE /api/v1/wishlist/{product_id}`

---

## 2. Carrinho Incremental (Incremental Cart)

O carrinho agora é gerenciado de forma incremental no backend para garantir que nenhum item seja perdido ao atualizar a página. Existe apenas **um único carrinho ativo** por utilizador.

- **Obter Carrinho Atual**: `GET /api/v1/cart/`
  - **Retorno**: `{ user_id, items: [{ product, quantidade }], total, updated_at }`
- **Adicionar ao Carrinho**: `POST /api/v1/cart/add`
  - **Body**: `{ "produtoId": "string", "quantidade": 1 }`
  - **Comportamento**: Se o produto já existir, a quantidade é somada.
- **Remover do Carrinho**: `DELETE /api/v1/cart/item/{product_id}`
  - **Comportamento**: Remove o produto completamente do carrinho.

---

## 3. Gestão de Membros e Convites

Novo fluxo de segurança: usuários convidados precisam aceitar o convite antes de se tornarem membros de uma bancada.

- **Enviar Convite**: `POST /api/v1/bancadas/{bancada_id}/members`
  - **Body**: `{ "usuario_email": "string", "role": "ADMIN" | "MEMBER" }`
- **Listar Meus Convites**: `GET /api/v1/bancadas/invitations/me`
  - **Retorno**: Lista de convites pendentes.
- **Aceitar Convite**: `POST /api/v1/bancadas/invitations/{invitation_id}/accept`
- **Rejeitar Convite**: `POST /api/v1/bancadas/invitations/{invitation_id}/reject`

### Notificação de Convite
O utilizador receberá uma notificação do tipo `BANCADA_INVITE`. O `payload` contém o `invitation_id` e o `bancada_id` para facilitar o redirecionamento ou ação direta no front.

---

## 4. Afiliados e Promoção de Produtos

Permite saber quais bancadas estão a promover um produto original.

- **Listar Afiliados de um Produto**: `GET /api/v1/products/{product_id}/affiliates`
  - **Uso**: Útil para o dono da bancada original ver quem mais está a vender o seu produto.
  - **Retorno**: Lista de produtos (cópias) em outras bancadas que apontam para este original.

---

## 5. Checkout e Pagamento (Lucros Rápidos)

Transforma o carrinho num pedido, realiza o pagamento via carteira e distribui os lucros imediatamente.

- **Finalizar Compra**: `POST /api/v1/orders/checkout`
  - **Processo**:
    1. Deduz saldo da `UserWallet`.
    2. Divide o valor por bancada participante.
    3. Notifica os donos das bancadas.
  - **Retorno**: `{ "status": "success", "order_id": "string", "message": "..." }`
- **Histórico de Pedidos**: `GET /api/v1/orders/my-orders`

### Notificações de Venda (Para o Vendedor)
O dono da bancada recebe uma notificação `type: "sale"` com o `order_id` e `delivery_id`. O front deve exibir um alerta **URGENTE** para que ele combine a entrega.

---

## 6. Métricas da Bancada

Permite ao dono da bancada acompanhar o desempenho em tempo real.

- **Endpoint**: `GET /api/v1/bancadas/{bancada_id}/metrics`
- **Retorno**:
  ```json
  {
    "views_count": 150,      // Número de visitantes únicos/vistos
    "products_count": 25,    // Total de produtos na bancada
    "followers_count": 80,   // Total de seguidores
    "purchases_count": 15,   // Quantidade de compras realizadas
    "total_revenue": 75000.0 // Faturamento total da bancada (Akz)
  }
  ```
- **Nota**: Este endpoint só pode ser acessado pelo OWNER ou ADMIN da bancada.

---

## 7. Histórico de Compras (Gestão Global)

Visualização de todos os pedidos realizados na plataforma para fins administrativos.

- **Endpoint**: `GET /api/v1/orders/all`
- **Populate**: Este endpoint já retorna o `user_id` (objeto User) e popula cada item do pedido com o objeto `product` e `bancada`.

---

## 8. Notificações com Paginação

As notificações agora suportam paginação para lidar com alto volume.

- **Endpoint**: `GET /api/v1/notifications/`
- **Query Params**:
  - `unread_only`: `true` | `false`
  - `skip`: Offset (Ex: 0)
  - `limit`: Quantidade por página (Ex: 20)
- **Ações**: Use o campo `payload` para saber se deve abrir um convite (`invitation_id`) ou ir para uma entrega (`delivery_id`).

---

## Códigos de Erro Comuns
- `400 Bad Request`: Saldo insuficiente na carteira ou carrinho vazio.
- `401 Unauthorized`: Token JWT ausente ou expirado.
- `403 Forbidden`: Acesso negado (sem permissão de gestão).
