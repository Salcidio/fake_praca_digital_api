
Esta documentação cobre as novas funcionalidades de Preferências de Usuário, Produtos e Stories.

> [!NOTE]
> **Populate Automático**: Todas as rotas de busca (GET) e criação (POST) retornam objetos relacionados populados para as Foreign Keys (ex: em vez de apenas `bancada_id` como string, você receberá o objeto completo da Bancada no mesmo campo).
> 
> **Nesting**: O campo `member_id` (em Produtos e Stories) é populado com o objeto do Membro, que por sua vez tem o campo `user_id` populado com o objeto completo do Usuário.

---

## 1. Preferências de Usuário (UserPreferences)

Permite que os usuários definam pesos para categorias de interesse, auxiliando na personalização do feed.

### Definir/Atualizar Preferência
**POST** `/api/v1/users/me/preferences`

**Auth:** Requerida (Bearer Token)

**Payload:**
```json
{
  "categoria_id": "uuid-da-categoria",
  "peso": 10
}
```

**Response:**
```json
{
  "id": "uuid-da-preferencia",
  "user_id": "uuid-do-usuario",
  "categoria_id": "uuid-da-categoria",
  "peso": 10,
  "updated_at": "2026-01-10T10:00:00"
}
```

---

## 2. Produtos (Produtos)

Gerenciamento de itens para venda nas bancadas.

### Criar Produto
**POST** `/api/v1/products/`

**Payload:**
```json
{
  "bancada_id": "uuid-da-bancada",
  "member_id": "uuid-do-membro",
  "nome": "Smartphone XYZ",
  "preco": 2500.00,
  "modo_venda": "imediata", 
  "disponivel_ate": "2026-12-31T23:59:59",
  "quantidade_lote": 1,
  "status": "available",
  "descricao": "Uma descrição detalhada do produto aqui...",
  "media": []
}
```

#### Valores de Enums para Produtos

| Campo | Valor | Descrição |
| :--- | :--- | :--- |
| **modo_venda** | `imediata` | Venda direta pronta entrega |
| | `live_only` | Apenas durante transmissões ao vivo |
| | `lote` | Venda conjunta de vários itens |
| | `encomenda` | Sob encomenda/pré-venda |
| **status** | `available` | Disponível para compra |
| | `out_of_stock` | Sem estoque no momento |
| | `paused` | Pausado temporariamente |
| | `deleted` | Marcado como removido |

#### Fluxo de Cadastro Sugerido
1.  **POST `/api/v1/products/`**: Cria a base do produto com os dados básicos (incluindo `descricao`).
2.  **POST `/api/v1/products/{id}/media`**: Envie um ou mais arquivos de imagem/vídeo. O servidor aplicará automaticamente a **marca d'água** da Praça Digital e retornará o objeto atualizado.

#### Exemplo de Integração (cURL)

**1. Criar Produto**
```bash
curl -X POST "http://localhost:8000/api/v1/products/" \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer SEU_TOKEN" \
     -d '{
       "bancada_id": "808f4cb4-...",
       "member_id": "c13d8e5e-...",
       "nome": "Camiseta Premium",
       "preco": 120.00,
       "modo_venda": "imediata",
       "descricao": "Camiseta 100% Algodão com marca dágua exclusiva."
     }'
```

**2. Enviar Múltiplas Mídias**
```bash
curl -X POST "http://localhost:8000/api/v1/products/{id}/media" \
     -H "Authorization: Bearer SEU_TOKEN" \
     -F "files=@foto1.jpg" \
     -F "files=@video_detalhes.mp4"
```

### Upload de Mídia (Com Marca d'Água)
**POST** `/api/v1/products/{product_id}/media`

**Format:** `multipart/form-data`
**Field:** `files` (Lista de Arquivos binários)

**Processamento:**
- Imagens e Vídeos recebem automaticamente o logotipo oficial no canto inferior direito.
- Suporta múltiplos arquivos em uma única requisição.

**Response:** Retorna o objeto `Product` atualizado com a nova URL na lista `media`.

---

## 3. Stories (Story)

Conteúdo temporário que expira em 24 horas por padrão.

### Criar Story
**POST** `/api/v1/stories/`

**Payload:**
```json
{
  "bancada_id": "uuid-da-bancada",
  "member_id": "uuid-do-membro",
  "story_type": "TEXT",
  "text_content": "Estamos em promoção!",
  "text_background": "SUNSET_ORANGE",
  "expires_at": null 
}
```
*Se `expires_at` for null, o sistema define automaticamente para +24h.*

### Upload de Mídia para Story
**POST** `/api/v1/stories/{story_id}/upload`

**Format:** `multipart/form-data`
**Field:** `file` (Imagem ou Vídeo)

### Listar Stories Ativos por Bancada
**GET** `/api/v1/stories/bancada/{bancada_id}`
*Filtra automaticamente stories que ainda não expiraram e estão ativos.*

### Listar TODOS os Stories da Bancada (Histórico)
**GET** `/api/v1/stories/bancada/{bancada_id}/all`
*Retorna todos os stories cadastrados, incluindo expirados e inativos.*

### Registrar Visualização
**POST** `/api/v1/stories/{story_id}/view`
*Incrementa o contador de visualizações.*

---

## Referência de Story Backgrounds (Enums)

Use estes valores para o campo `text_background`:

- `SUNSET_ORANGE`
- `OCEAN_BLUE`
- `FOREST_GREEN`
- `ROYAL_PURPLE`
- `MIDNIGHT_BLACK`
- `GOLDEN_LIGHT`
- `SKY_MORNING`
- `ROSE_PINK`
- `NEON_DARK`
- `MINIMAL_WHITE`

---

## 4. Atualização de Usuário (Campo `first_login`)

O modelo de Usuário agora possui o campo `first_login` (Boolean).
- **Default:** `true`
- **Uso Sugerido:** Após o usuário completar o onboarding ou fechar o tour inicial, o frontend deve atualizar este campo para `false` via PATCH/PUT no perfil do usuário (se implementado).
