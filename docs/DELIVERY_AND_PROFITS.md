# Documentação: Sistema de Logística e Repartição de Lucros (Praça Digital)

Este módulo implementa o fluxo completo de compra, desde a seleção do endereço com coordenadas GPS até a entrega final com pagamento via carteira e divisão de lucros.

## 1. Endereços com Geolocalização
Os usuários podem cadastrar endereços enviando `latitude` e `longitude`.
- **Endpoint:** `POST /users/me/addresses`
- **Campos:** `name`, `street`, `neighborhood`, `city`, `house_number`, `latitude`, `longitude`.

## 2. Fluxo de Compra e Entrega
1. **Checkout:** O cliente envia o `address_id`. O pedido é criado como `PENDING`. O sistema valida se há saldo na carteira.
   - **Endpoint:** `POST /orders/checkout`
2. **Preparação e Atribuição:** A bancada prepara o produto e atribui um entregador.
3. **Rastreamento:** O entregador atualiza sua posição em tempo real. O cliente pode visualizar as coordenadas.
   - **Endpoint:** `PATCH /orders/deliveries/{delivery_id}/location`
4. **Finalização e Pagamento:** Quando o produto é entregue, o sistema:
   - Marca a entrega como `delivered`.
   - Se for a última entrega do pedido, realiza o débito automático da `UserWallet`.
   - Distribui os lucros para as bancadas e afiliados.
   - **Endpoint:** `POST /orders/deliveries/{delivery_id}/complete`

## 3. Lógica de Lucros e Afiliados
O sistema rastreia automaticamente se um produto é um "clone" (afiliado). No momento do pagamento:
- **Dono Original:** Recebe o valor do produto menos a comissão do afiliado e a taxa da plataforma.
- **Afiliado:** Recebe a comissão definida no campo `percentagem_afiliacao` do produto.
- **Entregador:** Recebe a `delivery_fee` acordada no momento da atribuição. O crédito cai na sua carteira de bancada (se possuir uma) ou na carteira pessoal.
- **Plataforma:** Retém a taxa configurada (ex: 5%).

## 4. Gestão de Entregadores

### 4.1 Para o Entregador
1. **Ativar Perfil:** O usuário deve marcar `is_delivery_person: true` no seu cadastro.
2. **Perfil Profissional:** Preencher dados e documentos.
   - **Endpoint:** `POST /couriers/profile` (Enviar `license_number`, `vehicle_type`, `documents`).
3. **Gerir Convites:** Ver quais bancadas querem te contratar.
   - **Endpoint:** `GET /couriers/invitations`
   - **Aceitar:** `POST /couriers/invitations/{id}/accept`
4. **Minhas Entregas:** Ver lista de tarefas pendentes.
   - **Endpoint:** `GET /orders/courier/tasks`

### 4.2 Para a Bancada
1. **Procurar Entregadores:** Buscar usuários que querem trabalhar como entregadores.
   - **Endpoint:** `GET /users/search/delivery-people?query=nome`
2. **Convidar:** Enviar convite de afiliação.
   - **Endpoint:** `POST /bancadas/{id}/delivery-people` (Enviar `user_identifier`).
3. **Listar Equipe:** Ver entregadores e status (PENDING/ACCEPTED).
   - **Endpoint:** `GET /bancadas/{id}/delivery-people`

## 5. Área Administrativa (Admin)
Os gestores da plataforma devem validar os entregadores antes de operarem.
1. **Listar Pendentes:** `GET /managers/couriers/pending`
2. **Validar Documentos:** O admin revisa as URLs dos documentos no perfil.
3. **Aprovar/Rejeitar:** 
   - **Aprovar:** `POST /managers/couriers/{courier_id}/verify`
   - **Rejeitar:** `POST /managers/couriers/{courier_id}/reject` (Enviar `reason`).

---
*Nota: Todas as transações financeiras e de rastreio GPS dependem da verificação prévia do entregador pelo Admin.*
- O pagamento só é distribuído após a confirmação da entrega.
- Todas as movimentações são registradas na tabela `transactions` para auditoria.
