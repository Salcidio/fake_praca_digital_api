# Documentação Completa de Integração - Módulo AUTH

Este documento serve como guia técnico para o frontend integrar todo o fluxo de autenticação (Cadastro, Login e Verificação).

---

## 1. Fluxo de Cadastro (Signup)

O cadastro cria o utilizador, inicia a sessão automaticamente e **dispara o e-mail de verificação** instantaneamente.

**Endpoint:** `POST /auth/signup`

### Request Payload:
```json
{
  "username": "joao_silva",
  "email": "joao@exemplo.com",
  "full_name": "João Silva",
  "password": "senha_segura_123",
  "phone": "+351912345678" // Opcional
}
```

### Resposta (201 Created):
Retorna os tokens JWT para o utilizador já entrar logado.
```json
{
  "access_token": "eyJhbG...",
  "refresh_token": "eyJhbG...",
  "token_type": "bearer"
}
```

> [!NOTE]
> **Rollback de Segurança:** Se o sistema não conseguir enviar o e-mail de verificação (erro no provedor), o utilizador será apagado do banco e um erro 500 será retornado. Isso garante que não existam contas que não podem ser verificadas.

---

## 2. Fluxo de Login

**Endpoint:** `POST /auth/login` (OAuth2 Compatible)

### Request (Form Data):
- `username`: Email ou telefone
- `password`: Senha

### Resposta (200 OK):
```json
{
  "access_token": "eyJhbG...",
  "refresh_token": "eyJhbG...",
  "token_type": "bearer"
}
```

---

## 3. Verificação de Conta (Email/SMS)

O utilizador precisa de confirmar o código de 6 dígitos para marcar a conta como verificada (`is_verified: true`).

### A. Solicitar/Reenviar Código
Se o utilizador não recebeu o e-mail inicial ou precisa de um novo:
**Endpoint:** `POST /auth/verify-mail`  (ou `POST /auth/verify-number` para SMS)
**Payload:** `{"email": "joao@exemplo.com"}`

### B. Confirmar Código
**Endpoint:** `POST /auth/confirm-numberAndMail`
**Payload:**
```json
{
  "email": "joao@exemplo.com",
  "code": "123456"
}
```

---

## 4. Recuperação de Senha (Esqueci a Senha)

### Passo 1: Solicitar Código
Use o endpoint de verificação (`POST /auth/verify-mail`). O utilizador receberá o código no e-mail.

### Passo 2: Definir Nova Senha
**Endpoint:** `POST /auth/reset-password`
**Payload:**
```json
{
  "email": "joao@exemplo.com",
  "code": "123456",
  "new_password": "MinhaNovaSenhaTop"
}
```

---

## 5. Validação de Disponibilidade (UX)

Útil para validação em tempo real enquanto o utilizador digita no formulário.

- `GET /auth/verify/username/{username}` -> `{"status": true}` se existir.
- `GET /auth/verify/email/{email}` -> `{"status": true}` se existir.

---

## 6. Cabeçalho de Autorização
Para todas as rotas protegidas (ex: `/auth/me`), envie o token no header:
`Authorization: Bearer <access_token>`

---

## 7. Login Social com Google

O login social permite que o utilizador entre com a conta do Google. Se o e-mail não estiver cadastrado, uma nova conta será criada automaticamente (e já nascerá verificada).

**Endpoint:** `POST /auth/google`

### Request Payload:
```json
{
  "credential": "ID_TOKEN_JWT_DO_GOOGLE"
}
```

### Resposta (200 OK):
Retorna os tokens JWT da plataforma.
```json
{
  "access_token": "eyJhbG...",
  "refresh_token": "eyJhbG...",
  "token_type": "bearer"
}
```

---

## Guia de Integração Frontend (Google)

### 1. Configurar o Google Cloud Console
- Vá para [Google Cloud Console]( ).
- Crie um projeto ou selecione um existente.
- Em **APIs & Services > Credentials**, crie um **OAuth 2.0 Client ID** do tipo "Web Application".
- Adicione as URLs autorizadas (ex: `http://localhost:3000`).
- Copie o **Client ID** e coloque no seu `.env` do frontend e também no `.env` do backend (`GOOGLE_CLIENT_ID`).

### 2. Implementar no Frontend (Web)
Exemplo simplificado com o script nativo:

```html
<script src="https://accounts.google.com/gsi/client" async defer></script>
<div id="g_id_onload"
     data-client_id="SEU_CLIENT_ID.apps.googleusercontent.com"
     data-callback="handleCredentialResponse">
</div>
<div class="g_id_signin" data-type="standard"></div>

<script>
  function handleCredentialResponse(response) {
     // A 'response.credential' é o que deve enviar para o backend
     fetch('http://seu-api/api/v1/auth/google', {
       method: 'POST',
       headers: { 'Content-Type': 'application/json' },
       body: JSON.stringify({ credential: response.credential })
     })
     .then(res => res.json())
     .then(data => {
       // Salve os tokens (access_token/refresh_token) e redirecione o utilizador
     });
  }
</script>
```

---

---

## 8. Gestão de Senha em Contas Sociais

Utilizadores que se registam via Google não possuem uma senha local configurada no nosso sistema por padrão.

- **Redefinição de Senha**: Se um utilizador Google tentar pedir um reset de senha via e-mail, a API retornará um erro **400 Bad Request** com a mensagem: `"Esta conta utiliza login via Google. Por favor, use o botão de login social."`.
- **Identificação**: O frontend pode identificar o tipo de conta verificando o campo `auth_provider` na resposta do endpoint `/me` ou do login.

---

## Dicas para o Frontend
1. **Debug:** Durante o desenvolvimento, os códigos de verificação são impressos no terminal do servidor caso o e-mail demore a chegar.
2. **Expiração:** Os tokens de acesso duram 7 dias. Os códigos de verificação duram 15 minutos.
3. **Tipo de Provedor (`auth_provider`):** 
   - `local`: Login normal via e-mail/senha.
   - `google`: Login via Google. Esconda o botão de "Trocar Senha" para estes utilizadores.
4. **Erros:** 
   - `409 Conflict`: Username ou Email já em uso.
   - `400 Bad Request`: Código inválido, expirado ou tentativa de reset/login manual em conta social.
