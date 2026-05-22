# 📜 Diretriz Sólida: Sistema de Notificações - Praça Digital

Este documento define o padrão arquitetural e de integração para as notificações do ecossistema Praça Digital.

---

## 1. Arquitetura da Notificação

Cada notificação é composta por metadados básicos e um **Payload Dinâmico**.

- **Título**: Texto curto e direto (Ex: "Nova Venda!").
- **Descrição**: Detalhamento da ação (Ex: "O produto X foi vendido").
- **Type**: Identificador da lógica (determina o ícone e o destino no front).
- **Payload**: Objeto JSON com dados para ação imediata (IDs, Roles, Contexto).

---

## 2. Dicionário de Tipos e Ações

| Tipo | Origem | Ação no Clique (Frontend) |
| :--- | :--- | :--- |
| `BANCADA_INVITE` | Convite de Membro | Abrir **Modal de Decisão** (Aceitar/Rejeitar) usando `payload.invitation_id`. |
| `sale` | Venda Realizada | Redirecionar para **Detalhes da Entrega** usando `payload.delivery_id`. |
| `affiliation` | Repartilha de Produto | Redirecionar para **Lista de Afiliados** do produto `payload.original_product_id`. |
| `payment` | Wallet / Cashback | Redirecionar para **Extrato da Carteira**. |
| `system` | Avisos Gerais | Apenas marcar como lida ou mostrar detalhes em modal. |

---

## 3. Padrão de Integração (Frontend)

### Recomendações de Consumo:
1. **Real-time**: Realizar polling de curta duração (30s) ou verificar na mudança de rota.
2. **Badges**: O campo `total` com `unread_only=true` deve alimentar o contador global da barra de navegação.
3. **Persistência**: Notificações nunca expiram sozinhas, o usuário deve marcar como lidas ou apagá-las.

### Exemplo de Tratamento de Payload:
```javascript
const handleNotificationClick = (noti) => {
  const { type, payload } = noti;
  
  switch(type) {
    case 'BANCADA_INVITE':
      openInviteModal(payload.invitation_id);
      break;
    case 'sale':
      router.push(`/dashboard/deliveries/${payload.delivery_id}`);
      break;
    default:
      markAsRead(noti.id);
  }
}
```

---

## 4. Paginação e Performance

O endpoint `GET /notifications/` é paginado.
- Utilize `skip` e `limit` para carregamento infinito (Infinite Scroll).
- O campo `has_more` indica se há mais registros a serem carregados.

---

## 5. Próximos Passos (Evolução)
- Implementação de **Push Notifications** (Firebase/OneSignal).
- Agrupamento de notificações similares (Ex: "Você teve 5 novas vendas").
