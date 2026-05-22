# API Notifications - Documentação

## Modelo de Notificação
```json
{
  "id": "string",
  "user_id": "string (FK)",
  "titulo": "string",
  "descricao": "string",
  "link": "string | null",
  "type": "string",
  "read": false,
  "created_at": "2026-01-09T12:00:00",
  "updated_at": "2026-01-09T12:00:00"
}
```

## Endpoints

### 1. Listar Notificações
**GET** `/api/v1/notifications/?unread_only=true`

**Auth:** Requerida

**Response:**
```json
[
  {
    "id": "...",
    "user_id": "...",
    "titulo": "Nova mensagem",
    "descricao": "Você tem uma nova mensagem na bancada X",
    "link": "/bancadas/@loja",
    "type": "bancada",
    "read": false,
    "created_at": "2026-01-09T12:00:00",
    "updated_at": "2026-01-09T12:00:00"
  }
]
```

### 2. Marcar como Lida
**POST** `/api/v1/notifications/{notification_id}/read`

**Auth:** Requerida

**Response:** Objeto Notification atualizado

### 3. Marcar Todas como Lidas
**POST** `/api/v1/notifications/mark-all-read`

**Auth:** Requerida

**Response:** 204 No Content

### 4. Deletar Notificação
**DELETE** `/api/v1/notifications/{notification_id}`

**Auth:** Requerida

**Response:** 204 No Content

## Tipos de Notificação
- `bancada`: Relacionada a bancadas
- `system`: Sistema
- `payment`: Pagamentos
- [Customizável conforme necessidade]
