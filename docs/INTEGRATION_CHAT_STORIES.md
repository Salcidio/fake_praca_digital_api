# Guia de Integração: Chat, WebSockets e Stories

Este documento fornece as instruções essenciais para a equipa de Frontend integrar as funcionalidades de Chat em Tempo Real, resposta a Stories e gestão de *Stars*.

---

## 1. WebSockets (Tempo Real)

A comunicação em tempo real para o Chat foi implementada sobre WebSockets nativos do FastAPI. Cada chat possui uma "sala" (room) isolada.

### Conexão ao WebSocket
Para conectar e ouvir as mensagens em tempo real de uma conversa específica:

**URL de Conexão:**
`wss://<api-url>/ws/chat/{chat_id}`

**Exemplo em JavaScript:**
```javascript
const chatId = "65a123bcdef456";
const socket = new WebSocket(`wss:/API/ws/chat/${chatId}`);

socket.onopen = () => {
  console.log("Conectado à sala de chat!");
};

socket.onmessage = (event) => {
  const payload = JSON.parse(event.data);
  
  if (payload.event === "NEW_MESSAGE") {
    const newMessage = payload.data;
    console.log("Nova Mensagem Recebida:", newMessage);
    // TODO: Adicionar a `newMessage` ao state/UI do Chat
  }
};

socket.onclose = () => {
  console.log("Desconectado do chat.");
};
```

---

## 2. API REST do Chat

### 2.1. Iniciar ou Obter uma Conversa
Se o cliente quiser falar com a bancada, primeiro precisa obter o `chat_id`.

- **Endpoint:** `POST /api/v1/chat/start/{bancada_id}`
- **Auth:** Bearer Token (Cliente Logado)
- **Resposta Sucesso (200 OK):**
```json
{
  "id": "67cf20e4...",
  "cliente_id": "user123...",
  "bancada_id": "bancada123...",
  "last_message_at": "2026-03-10T15:00:00.000Z",
  "created_at": "2026-03-10T14:00:00.000Z"
}
```

### 2.2. Listar Histórico de Mensagens
Para carregar as mensagens passadas ao abrir o ecrã do Chat.

- **Endpoint:** `GET /api/v1/chat/{chat_id}/messages?skip=0&limit=50`
- **Auth:** Bearer Token
- **Resposta Sucesso (200 OK):**
```json
[
  {
    "id": "msg123",
    "chat_id": "67cf20e4...",
    "sender_id": "user123...",
    "sender_type": "USER",
    "text": "Olá, queria saber se vendem a vulso?",
    "story_id": null,
    "is_read": false,
    "created_at": "2026-03-10T15:00:00.000Z",
    "sender_data": {
      "id": "user123...",
      "name": "João",
      "avatar": "https://..."
    },
    "story_data": null
  }
]
```

### 2.3. Enviar Mensagem (Cliente -> Bancada)
Para usar quando o Cliente escreve algo. Se for a responder a um Story, enviar o `story_id`.

- **Endpoint:** `POST /api/v1/chat/{chat_id}/message/user`
- **Auth:** Bearer Token (Cliente)
- **Body:**
```json
{
  "text": "Qual o preço desta camisola?",
  "story_id": "story123..." // Opcional
}
```

### 2.4. Enviar Mensagem (Bancada -> Cliente)
Para usar pelo painel de gestão da Bancada (Staff).

- **Endpoint:** `POST /api/v1/chat/{chat_id}/message/bancada/{member_id}`
- **Auth:** Bearer Token (Membro da Bancada)
- **Body:**
```json
{
  "text": "Olá! Sim, custa 5.000 Kz.",
  "story_id": null
}
```

---

## 3. Stories: Dar "Star" ⭐

Em vez de "Likes" clássicos, usamos "Stars" nos Stories. O endpoint é de toggle (Liga/Desliga).

- **Endpoint:** `POST /api/v1/stories/{story_id}/star`
- **Auth:** Bearer Token (Cliente)
- **Como funciona:** Se o utilizador já deu Star, a chamada remove o Star. Se não deu, adiciona.
- **Resposta Sucesso (200 OK):**
Retorna o objeto `StoryResponse` atualizado.
```json
{
  "id": "story123...",
  "bancada_id": "bancada123...",
  "story_type": "IMAGE",
  "media_url": "https://...",
  "view_count": 120,
  "stars": [
    "user_id_1",
    "user_id_2"
  ],
  "has_starred": true,
  "expires_at": "2026-03-11T12:00:00.000Z"
}
```

### Verificando se o Utilizador deu "Star":
A nova propriedade **`has_starred`** presente na resposta das queries a stories já devolve `true` ou `false` consuante o utilizador autenticado já tenha colocado uma estrela no story ou não. Esta flag otimiza o trabalho no frontend de não ser necessário processar as arrays localmente.

---

## 4. Contagem de Mensagens Não Lidas (Badges)

Para exibir contadores (Badges) na UI, existem endpoints específicos:

### 4.1. Para o Cliente (Geral)
Retorna o total de mensagens não lidas em todas as bancadas com quem o cliente fala.
- **Endpoint:** `GET /api/v1/chat/unread-count`
- **Resposta:** `{"count": 5}`

### 4.2. Para a Bancada (Painel de Gestão)
Retorna o total de mensagens não lidas de clientes pendentes para aquela bancada.
- **Endpoint:** `GET /api/v1/chat/unread-count/bancada/{bancada_id}`
- **Resposta:** `{"count": 12}`


---

## 4. Fluxo Prático (Frontend - Responder a Story)

Para construir a UI do "Responder ao Story":

1. O utilizador começa a escrever na caixa de input por cima do Story.
2. O Frontend faz um POST para `/api/v1/chat/start/{story.bancada_id}` para obter o `chat_id`.
3. O Frontend faz um POST para `/api/v1/chat/{chat_id}/message/user` enviando:
   ```json
   {
     "text": "Ainda têm em stock?",
     "story_id": "ID_DO_STORY"
   }
   ```
4. O servidor regista a mensagem ligada a este story, e lança o evento WebSockets. Tanto o ecrã do cliente (se tiver a sala de chat aberta) como o painel da Bancada recebem o `NEW_MESSAGE` imediatamente.

---

## 5. Painel da Bancada: Gestão de Conversas e Auditoria

Os membros da bancada (Staff) precisam de uma visão global de quem está a contactar a loja.

### 5.1. Listar todas as conversas da Bancada
- **Endpoint:** `GET /api/v1/chat/bancada/{bancada_id}`
- **Auth:** Bearer Token (Staff Member)
- **Resposta:** Lista de objetos `ChatResponse` contendo o `cliente_data` e a `last_message`.

### 5.2. Auditoria de Respostas (Quem respondeu?)
Sempre que uma mensagem é enviada pela bancada, o campo `sender_type` é marcado como `"MEMBER"` e o `sender_id` contém o ID do membro da staff (`BancadaMember`).

Ao listar as mensagens (`GET /api/v1/chat/{chat_id}/messages`), o objeto `sender_data` para membros staff terá esta estrutura:

```json
"sender_data": {
  "id": "member_abc_123",
  "name": "Carlos Gerente",
  "role": "ADMIN",
  "avatar": "https://..."
}
```
**Nota:** Isto permite que o cliente saiba qual funcionário o está a atender e permite auditoria interna no painel de gestão.

### 5.3. Enviar Resposta como Staff
O staff deve usar o endpoint específico para membros:
- **Endpoint:** `POST /api/v1/chat/{chat_id}/message/bancada/{member_id}`
- **Importante:** O `member_id` deve ser o ID do vínculo do utilizador atual com a bancada (BancadaMember.id).

