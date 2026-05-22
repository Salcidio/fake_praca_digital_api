# Guia de Integração: Filtros de Categoria no Feed

Esta atualização permite que os usuários filtrem o feed de descoberta e as listas de produtos por categorias específicas.

## 1. Listar Categorias Disponíveis

Antes de filtrar, você deve obter a lista de categorias para exibir no seu componente de filtro (ex: Chips ou Tabs).

**Endpoint:** `GET /api/v1/product-categories/`

**Resposta:**
```json
[
  {
    "id": "cat_123",
    "name": "Eletrônicos",
    "icon": "cpu",
    "is_active": true
  },
  ...
]
```

---

## 2. Filtrar o Feed de Descoberta

Para filtrar o feed, passe o `id` da categoria selecionada no parâmetro `category_id`.

**Endpoint:** `GET /api/v1/feed/?category_id={ID_DA_CATEGORIA}`

**Parâmetros de Query:**
- `category_id` (opcional): O ID da categoria desejada.
- `page` (opcional): Número da página (padrão: 1).
- `size` (opcional): Itens por página (padrão: 10).

**Comportamento:**
- O feed retornará prioritariamente **Produtos** da categoria especificada.
- **Stories** continuarão aparecendo baseados em relevância (score), mas a mistura será ajustada para os produtos filtrados.
- Caso `category_id` não seja enviado, o feed retorna a mistura global padrão.

---

## 3. Filtrar Listagem de Produtos

Também é possível filtrar a listagem geral de produtos.

**Endpoint:** `GET /api/v1/products/?category_id={ID_DA_CATEGORIA}&page=1&size=10`

**Parâmetros de Query:**
- `category_id` (opcional): O ID da categoria.
- `page` (opcional): Número da página (padrão: 1).
- `size` (opcional): Itens por página (padrão: 10).

**Resposta:**
A resposta agora segue uma estrutura paginada, igual ao feed:
```json
{
  "items": [...],
  "pagination": {
    "total": 100,
    "page": 1,
    "size": 10,
    "has_more": true
  }
}
```

---

## 4. Cadastrar / Atualizar Produtos com Categoria

Ao criar ou editar um produto, você deve enviar o campo `categoria_produto_id` com o ID da categoria desejada.

**Endpoint:** `POST /api/v1/products/` ou `PATCH /api/v1/products/{id}`

**Exemplo de Payload:**
```json
{
  "nome": "Smartphone X",
  "preco": 1500.00,
  "categoria_produto_id": "69623d31ce2f63a63...",
  ...
}
```

> [!IMPORTANT]
> O campo `categoria_produto_id` é opcional para evitar erros em produtos legados, mas é **altamente recomendado** para que o produto apareça nos filtros do feed de descoberta.

---

## 6. Smart Discovery (Algoritmo Inteligente)

O feed não é mais apenas uma lista aleatória. Ele agora utiliza um algoritmo de ranking que considera:

1.  **Freshness (Recência)**: Itens novos (últimas 24h-48h) ganham um impulso automático no topo.
2.  **Popularidade (Score)**: Conteúdo com mais interações e visualizações é priorizado.
3.  **Personalização**: Se o utilizador estiver logado, o feed cruzará os seus interesses salvos em `UserPreferences` com as categorias das bancadas e produtos.
4.  **Antigravity (Diversidade)**: Implementamos uma penalização de 30% no score de itens de uma mesma bancada se ela já apareceu no feed atual, garantindo que o utilizador veja uma mistura variada de vendedores.

> [!TIP]
> Para tirar o melhor proveito da personalização, garanta que o app envie o token de autenticação nos headers das requisições ao feed.

---

## 7. Dicas de UI/UX

- **Estado "Tudo"**: Ao limpar o filtro ou selecionar "Todos", basta não enviar o `category_id`.
- **Variedade**: O feed agora possui um componente de randomização. Se o usuário recarregar o feed (pull-to-refresh) com os mesmos parâmetros, a ordem dos itens com pontuações similares pode mudar, oferecendo uma experiência mais "viva".
- **Ícones**: Utilize o campo `icon` retornado na categoria para exibir ícones correspondentes no app (ex: usando Lucide ou Phosphor Icons).
