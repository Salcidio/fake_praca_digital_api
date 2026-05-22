# Guia de Integração: Discovery Feed (Scroll Infinito)

Este documento descreve como o frontend deve consumir a nova API de Feed e como dispor os elementos para uma experiência premium de descoberta.

## 1. Estrutura da API (`GET /api/v1/feed`)

O feed retorna uma lista mista de **Produtos** e **Stories** (Baseado em Score).

### Exemplo de Resposta:
```json
{
  "items": [
    {
      "type": "STORY_GROUP",
      "score": 100,
      "data": {
        "Bancada": {
          "id": "...",
          "name": "Nome da Loja",
          "stories": [...]
        }
      }
    },
    {
      "type": "PRODUCT",
      "score": 85,
      "data": {
        "id": "...",
        "nome": "Smartphone X",
        "preco": 1500.0,
        "media": ["url_imagem"]
      }
    }
  ],
  "pagination": {
    "total": 150,
    "page": 1,
    "size": 10,
    "has_more": true
  }
}
```

## 2. Disposição do Frontend (Layout)

Para um design "Wow", sugerimos a seguinte disposição:

### A. Cabeçalho Dinâmico (Stories)
No topo do feed, mantenha um carrossel horizontal apenas com os círculos de Stories das bancadas (estilo Instagram).
- **Ação**: Ao clicar, abre o visualizador de stories em tela cheia.

### B. Feed Mix (Grid Vertical/Masonry)
Abaixo do carrossel, utilize um layout **Masonry** ou **Grid Irregular** para os itens do feed:
- **Produtos**: Cards elegantes com imagem em destaque, preço e botão de ação rápida.
- **Destaques de Stories**: Ocasionalmente, um card maior que mostra uma prévia de um story de uma bancada com alto score.

### C. Sistema de Score & Variedade
- **Impacto no Front**: Itens com Score alto (>90) podem ocupar **2 colunas** no grid para chamar mais atenção.
- **Variedade**: O backend já entrega a lista ordenada por score. O frontend apenas renderiza na ordem recebida para garantir que o usuário veja sempre algo "novo" e "relevante".

## 3. Implementação do Scroll Infinito

1. Carregue a `page=1`.
2. Use o `IntersectionObserver` no último elemento da lista.
3. Quando visível e `has_more: true`, dispare a chamada para `page=2`.
4. Adicione um **Skeleton Screen** (shimmer effect) enquanto os novos itens carregam para manter a percepção de performance.

---

> [!TIP]
> **Performance Visual**: Como o feed terá vídeos e imagens, utilize o atributo `loading="lazy"` para imagens e `preload="metadata"` para vídeos que não estão na viewport imediata.
