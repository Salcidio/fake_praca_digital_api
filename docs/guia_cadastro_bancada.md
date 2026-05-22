# Guia de Cadastro Completo de Bancada - Praça Digital

Este documento descreve o fluxo ideal para cadastrar uma bancada de forma rápida e completa.

## 🚀 Fluxo Rápido (Workflow)

Para um cadastro eficiente, siga esta ordem:

### 1. Autenticação
Obtenha seu token de acesso.
- **POST** `/api/v1/auth/login`
- **Dica**: Use o botão **Authorize** no Swagger para manter a sessão ativa.

### 2. Consultar Minhas Bancadas (Opcional)
Veja todas as bancadas em que você participa e seu cargo em cada uma.
- **GET** `/api/v1/bancadas/my-bancadas`
- Retorna um array com objetos contendo `bancada` (dados completos) e `role` (seu cargo).

### 3. Escolha da Categoria
Verifique as categorias disponíveis para vincular à sua bancada.
- **GET** `/api/v1/bancadas/categories/all`
- Copie o `id` da categoria desejada.

### 4. Criação da Bancada (O Coração)
Envie os dados básicos. O slug será gerado automaticamente (ex: `@minhaloja`).
- **POST** `/api/v1/bancadas/`
- **Body**:
```json
{
  "name": "Minha Loja Top",
  "category_id": "ID_DA_CATEGORIA_COPIADO",
  "description": "A melhor loja da Praça!",
  "contacts": [
    { "type": "whatsapp", "value": "244900000000" },
    { "type": "instagram", "value": "@minhaloja" },
    { "type": "facebook", "value": "facebook.com/minhaloja" }
  ]
}
```

> **Nota**: O campo `contacts` agora é um **array** para suportar múltiplas redes sociais. O usuário que cria a bancada é automaticamente definido como **OWNER** com permissões máximas.

### 5. Upload de Imagens (Identidade Visual)
Destaque sua bancada com Logo e Capa. As imagens são salvas com segurança no **Backblaze B2**.
- **POST** `/api/v1/bancadas/{id}/logo` (Envie o arquivo como `Multipart/form-data`)
- **POST** `/api/v1/bancadas/{id}/cover` (Envie o arquivo como `Multipart/form-data`)

### 6. Localização
Diga onde seus clientes podem te encontrar ou onde você entrega.
- **POST** `/api/v1/bancadas/{id}/addresses`
- **Body**:
```json
{
  "name": "Loja Principal",
  "description": "Rua X, Edifício Y, Sala 10"
}
```

### 7. Gerenciamento de Membros (Equipe)
Adicione outros usuários à sua bancada por **email**. Apenas OWNER ou ADMIN podem adicionar membros.
- **POST** `/api/v1/bancadas/{bancada_id}/members`
- **Body**:
```json
{
  "usuario_email": "colaborador@example.com",
  "role": "ADMIN"
}
```

> **Cargos Disponíveis**:
> - **OWNER**: Criador da bancada, permissões máximas (apenas 1 por bancada).
> - **ADMIN**: Pode gerenciar membros e editar informações.
> - **MEMBER**: Participante regular.

> **Validações**:
> - O sistema verifica se o email existe na plataforma antes de adicionar.
> - O endpoint valida se o usuário autenticado (`req.userId`) tem permissão para adicionar membros.
> - Não é possível criar novos OWNERs após a criação da bancada.

---

## 🛠 Dicas para Credibilidade
1. **Slug Automático**: O sistema prefixa o nome com `@`. Se o nome for "Moda Tech", seu slug será `@modatech`. Isso gera confiança imediata.
2. **Imagens de Alta Qualidade**: Utilize imagens leves mas nítidas. O Backblaze B2 garante que elas carreguem rápido para o usuário final.
3. **Contatos Múltiplos**: Preencha o array `contacts` com várias redes sociais para maximizar o alcance e facilitar o fechamento de vendas.
4. **Equipe Organizada**: Utilize os cargos ADMIN e MEMBER para delegar responsabilidades sem comprometer a segurança.

---

## Verifique no Swagger!!!!!!!
Todos os endpoints acima estão documentados e testáveis em:
`http://localhost:8000/docs#bancadas`
