# Documentação API - Bancadas System

Esta documentação técnica descreve todos os endpoints, estruturas de dados e respostas do sistema de Bancadas da Praça Digital.

---

## 📋 Estruturas de Dados

### Bancada (Completo)

```json
{
  "id": "string",
  "name": "string",
  "slug": "string (@prefixo)",
  "description": "string",
  "category_id": "string (FK)",
  "owner_id": "string (FK)",
  "logo": "string (URL)",
  "cover": "string (URL)",
  "contacts": [
    { "type": "whatsapp", "value": "244900000000" },
    { "type": "instagram", "value": "@username" }
  ],
  "social_links": {},
  "is_verified": false,
  "is_active": true,
  "created_at": "2026-01-09T12:00:00",
  "updated_at": "2026-01-09T12:00:00"
}
```

### Category

```json
{
  "id": "string",
  "name": "string",
  "icon": "string (URL)",
  "is_active": true
}
```

### BancadaAddress

```json
{
  "id": "string",
  "bancada_id": "string (FK)",
  "name": "string",
  "description": "string"
}
```

### BancadaMember

```json
{
  "id": "string",
  "bancada_id": "string (FK)",
  "user_id": "string (FK)",
  "role": "OWNER | ADMIN | MEMBER",
  "created_at": "2026-01-09T12:00:00"
}
```

---

## 🔐 Autenticação

Todos os endpoints protegidos requerem Bearer Token no header:

```
Authorization: Bearer {seu_token_jwt}
```

---

## 📍 Endpoints

### 1. Criar Bancada

**POST** `/api/v1/bancadas/`

**Autenticação:** Requerida

**Request Body:**

```json
{
  "name": "Minha Loja",
  "category_id": "507f1f77bcf86cd799439011",
  "description": "A melhor loja da Praça",
  "contacts": [
    { "type": "whatsapp", "value": "244900000000" },
    { "type": "instagram", "value": "@minhaloja" }
  ],
  "social_links": {
    "facebook": "facebook.com/minhaloja"
  }
}
```

**Response (201):**

```json
{
  "id": "507f1f77bcf86cd799439012",
  "name": "Minha Loja",
  "slug": "@minhaloja",
  "description": "A melhor loja da Praça",
  "category_id": "507f1f77bcf86cd799439011",
  "owner_id": "507f1f77bcf86cd799439999",
  "logo": null,
  "cover": null,
  "contacts": [
    { "type": "whatsapp", "value": "244900000000" },
    { "type": "instagram", "value": "@minhaloja" }
  ],
  "social_links": {
    "facebook": "facebook.com/minhaloja"
  },
  "is_verified": false,
  "is_active": true,
  "created_at": "2026-01-09T12:00:00",
  "updated_at": "2026-01-09T12:00:00"
}
```

**Observações:**

- O `slug` é gerado automaticamente a partir do `name`
- O `owner_id` é automaticamente definido como o usuário autenticado
- Um registro `BancadaMember` com `role: "OWNER"` é criado automaticamente

---

### 2. Listar Todas as Bancadas

**GET** `/api/v1/bancadas/?category={category_id}`

**Autenticação:** Não requerida

**Query Parameters:**

- `category` (opcional): ID da categoria para filtrar

**Response (200):**

```json
[
  {
    "id": "507f1f77bcf86cd799439012",
    "name": "Minha Loja",
    "slug": "@minhaloja",
    "description": "...",
    "category_id": "507f1f77bcf86cd799439011",
    "owner_id": "507f1f77bcf86cd799439999",
    ...
  }
]
```

---

### 3. Buscar Minhas Bancadas

**GET** `/api/v1/bancadas/my-bancadas`

**Autenticação:** Requerida

**Response (200):**

```json
[
  {
    "bancada": {
      "id": "507f1f77bcf86cd799439012",
      "name": "Minha Loja",
      "slug": "@minhaloja",
      "owner_id": "507f1f77bcf86cd799439999",
      ...
    },
    "role": "OWNER"
  },
  {
    "bancada": {
      "id": "507f1f77bcf86cd799439013",
      "name": "Outra Bancada",
      "slug": "@outrabancada",
      "owner_id": "507f1f77bcf86cd799439888",
      ...
    },
    "role": "ADMIN"
  }
]
```

---

### 4. Buscar Bancada por Slug

**GET** `/api/v1/bancadas/{slug}`

**Autenticação:** Não requerida

**Exemplo:** `/api/v1/bancadas/@minhaloja`

**Response (200):** (Objeto Bancada completo)

**Response (404):**

```json
{
  "detail": "Bancada não encontrada."
}
```

---

### 5. Atualizar Bancada

**PATCH** `/api/v1/bancadas/{bancada_id}`

**Autenticação:** Requerida (OWNER ou ADMIN)

**Request Body (Parcial):**

```json
{
  "description": "Nova descrição",
  "contacts": [{ "type": "email", "value": "contato@loja.com" }],
  "is_active": true
}
```

**Response (200):** (Objeto Bancada atualizado)

**Response (403):**

```json
{
  "detail": "Você não tem permissão para editar esta bancada."
}
```

---

### 6. Upload de Logo

**POST** `/api/v1/bancadas/{bancada_id}/logo`

**Autenticação:** Requerida (OWNER ou ADMIN)

**Content-Type:** `multipart/form-data`

**Form Data:**

- `file`: Arquivo de imagem

**Response (200):** (Objeto Bancada com logo atualizado)

**Response (500):**

```json
{
  "detail": "Erro ao fazer upload da imagem."
}
```

---

### 7. Upload de Capa

**POST** `/api/v1/bancadas/{bancada_id}/cover`

**Autenticação:** Requerida (OWNER ou ADMIN)

**Content-Type:** `multipart/form-data`

**Form Data:**

- `file`: Arquivo de imagem

**Response (200):** (Objeto Bancada com cover atualizado)

---

### 8. Adicionar Membro por Email

**POST** `/api/v1/bancadas/{bancada_id}/members`

**Autenticação:** Requerida (OWNER ou ADMIN)

**Request Body:**

```json
{
  "usuario_email": "colaborador@example.com",
  "role": "ADMIN"
}
```

**Response (200):**

```json
{
  "id": "507f1f77bcf86cd799439020",
  "bancada_id": "507f1f77bcf86cd799439012",
  "user_id": "507f1f77bcf86cd799439777",
  "role": "ADMIN",
  "created_at": "2026-01-09T12:30:00"
}
```

**Response (404):**

```json
{
  "detail": "Usuário com email colaborador@example.com não encontrado."
}
```

**Response (400):**

```json
{
  "detail": "Não é possível definir um novo OWNER. Apenas um OWNER por bancada."
}
```

---

### 9. Adicionar Endereço

**POST** `/api/v1/bancadas/{bancada_id}/addresses`

**Autenticação:** Requerida (OWNER ou ADMIN)

**Request Body:**

```json
{
  "name": "Loja Principal",
  "description": "Rua ABC, Nº 123, Luanda"
}
```

**Response (200):**

```json
{
  "id": "507f1f77bcf86cd799439030",
  "bancada_id": "507f1f77bcf86cd799439012",
  "name": "Loja Principal",
  "description": "Rua ABC, Nº 123, Luanda"
}
```

---

### 10. Listar Endereços

**GET** `/api/v1/bancadas/{bancada_id}/addresses`

**Autenticação:** Não requerida

**Response (200):**

```json
[
  {
    "id": "507f1f77bcf86cd799439030",
    "bancada_id": "507f1f77bcf86cd799439012",
    "name": "Loja Principal",
    "description": "Rua ABC, Nº 123, Luanda"
  }
]
```

---

### 11. Criar Categoria (Admin)

**POST** `/api/v1/bancadas/categories`

**Autenticação:** Requerida (Admin)

**Request Body:**

```json
{
  "name": "Eletrônicos",
  "icon": "https://...",
  "is_active": true
}
```

**Response (201):**

```json
{
  "id": "507f1f77bcf86cd799439011",
  "name": "Eletrônicos",
  "icon": "https://...",
  "is_active": true
}
```

---

### 12. Listar Categorias

**GET** `/api/v1/bancadas/categories/all`

**Autenticação:** Não requerida

**Response (200):**

```json
[
  {
    "id": "507f1f77bcf86cd799439011",
    "name": "Eletrônicos",
    "icon": "https://...",
    "is_active": true
  }
]
```

---

## 🔑 Campos Importantes

### owner_id

- **Tipo:** ForeignKey → users
- **Preenchido:** Automaticamente na criação
- **Uso:** Identifica o dono da bancada de forma direta
- **Benefício:** Acesso rápido sem consultar `BancadaMember`

### slug

- **Tipo:** String (único)
- **Formato:** `@nomedabancada` (sem espaços, sem acentos)
- **Geração:** Automática a partir do `name`
- **Exemplo:** "Moda Tech" → `@modatech`

### contacts

- **Tipo:** Array de objetos
- **Estrutura:** `[{ "type": "...", "value": "..." }]`
- **Tipos comuns:** whatsapp, instagram, facebook, email, telefone

---

## Regras de Negócio

1. **Único OWNER:** Cada bancada tem apenas 1 OWNER (criador)
2. **Permissões:**
   - OWNER: Todas as permissões
   - ADMIN: Gerenciar membros, editar bancada, adicionar endereços
   - MEMBER: Visualizar (futuramente: postar produtos)
3. **Slug Único:** Não pode haver dois slugs iguais
4. **Cascata:** Se um usuário for deletado, suas bancadas como OWNER também são deletadas
5. **Email Validation:** Ao adicionar membros, o email deve existir no sistema

---

## 🧪 Testando

Todos os endpoints estão documentados e testáveis em:
**Swagger UI:** `http://localhost:8000/docs`
