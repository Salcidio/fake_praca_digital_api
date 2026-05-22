import random
from datetime import datetime, timedelta
from typing import Optional
from fastapi import HTTPException
import jwt
from core.config import settings
from core.security import verify_password, create_access_token, create_refresh_token, get_password_hash
from modules.users.model import User, LoginRecord
from modules.auth.model import VerificationCode
from integrations.email.service import email_service
from integrations.sms.service import sms_service
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests

# In-memory rate limiter: { identifier: { "attempts": int, "lockout_until": datetime | None } }
_login_attempts: dict = {}

MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_MINUTES = 10

class AuthService:
    @staticmethod
    def _check_rate_limit(identifier: str) -> None:
        """Raises 429 if the identifier is currently locked out."""
        entry = _login_attempts.get(identifier)
        if entry and entry.get("lockout_until"):
            if datetime.utcnow() < entry["lockout_until"]:
                remaining = int((entry["lockout_until"] - datetime.utcnow()).total_seconds() / 60) + 1
                raise HTTPException(
                    status_code=429,
                    detail=f"Conta temporariamente bloqueada devido a múltiplas tentativas incorretas. Tente novamente em {remaining} minuto(s)."
                )
            else:
                # Lockout expired — reset
                _login_attempts.pop(identifier, None)

    @staticmethod
    def _record_failed_attempt(identifier: str) -> None:
        """Increments failed attempt counter; sets lockout after MAX_LOGIN_ATTEMPTS."""
        entry = _login_attempts.setdefault(identifier, {"attempts": 0, "lockout_until": None})
        entry["attempts"] += 1
        print(f"[RATE LIMIT] {identifier} — tentativa {entry['attempts']} de {MAX_LOGIN_ATTEMPTS}")
        if entry["attempts"] >= MAX_LOGIN_ATTEMPTS:
            entry["lockout_until"] = datetime.utcnow() + timedelta(minutes=LOCKOUT_MINUTES)
            print(f"[RATE LIMIT] {identifier} bloqueado até {entry['lockout_until']}")

    @staticmethod
    def _reset_attempts(identifier: str) -> None:
        """Resets the failed attempt counter after a successful login."""
        _login_attempts.pop(identifier, None)

    @staticmethod
    async def authenticate(identifier: str, password: str, ip_address: Optional[str] = None):
        # Verifica rate limit antes de qualquer operação
        AuthService._check_rate_limit(identifier)

        # Detecta se é email (contém @) ou telefone
        print(f"[AUTH] Tentando autenticar com identifier: {identifier}")
        
        if "@" in identifier:
            print(f"[AUTH] Identificado como EMAIL, buscando por: {identifier}")
            user = await User.find({"email": identifier}).first()
        else:
            print(f"[AUTH] Identificado como TELEFONE, buscando por: {identifier}")
            user = await User.find({"phone": identifier}).first()
        
        print(f"[AUTH] Usuário encontrado: {user}")
        
        if not user:
            print("[AUTH] ❌ Usuário não encontrado")
            AuthService._record_failed_attempt(identifier)
            raise HTTPException(status_code=401, detail="Email/Telefone ou senha incorretos")
        
        # Bloqueia login via senha para contas sociais (Google) no login comum
        if getattr(user, "auth_provider", "local") != "local":
            msg = f"Esta conta utiliza login via {user.auth_provider.capitalize()}. Por favor, use o botão de login social."
            print(f"[AUTH]  {msg}")
            raise HTTPException(
                status_code=400,
                detail=msg
            )
        
        password_valid = verify_password(password, user.password_hash)
        print(f"[AUTH] Senha válida: {password_valid}")
        
        if not password_valid:
            print("[AUTH] ❌ Senha incorreta")
            AuthService._record_failed_attempt(identifier)
            raise HTTPException(status_code=401, detail="Email/Telefone ou senha incorretos")
        
        # Login bem-sucedido — reseta o contador de tentativas
        AuthService._reset_attempts(identifier)

        # Atualiza o último login do usuário
        user.last_login = datetime.utcnow()
        await user.save()
        
        # Registra o histórico de login
        login_record = LoginRecord(
            user_id=user.id,
            ip_address=ip_address or "unknown"
        )
        await login_record.save()
        
        return {
            "access_token": create_access_token(user.id),
            "refresh_token": create_refresh_token(user.id)
        }

    @staticmethod
    async def refresh_token(token: str):
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            if payload.get("type") != "refresh":
                raise HTTPException(status_code=401, detail="Token inválido")
            
            user_id = payload.get("sub")
            return {
                "access_token": create_access_token(user_id),
                "refresh_token": create_refresh_token(user_id)
            }
        except Exception:
            raise HTTPException(status_code=401, detail="Token expirado ou inválido")

    @staticmethod
    async def generate_and_send_code(email: Optional[str] = None, phone: Optional[str] = None):
        code = str(random.randint(100000, 999999))
        expires_at = datetime.utcnow() + timedelta(minutes=settings.VERIFICATION_CODE_EXPIRE_MINUTES)
        
        # Salva no banco
        v_code = VerificationCode(
            email=email,
            phone=phone,
            code=code,
            expires_at=expires_at
        )
        await v_code.save()
        
        print(f"\n[DEBUG AUTH] CÓDIGO GERADO para {email or phone}: {code}\n")
        
        if email:
            await email_service.send_email(
                to_email=email,
                subject="Seu código de verificação",
                template_name="verification.html",
                context={"code": code}
            )
        
        if phone:
            await sms_service.send_sms(phone, f"Seu código de verificação Praca Digital é: {code}")
            
        return {"message": "Código enviado com sucesso"}

    @staticmethod
    async def confirm_code(code: str, email: Optional[str] = None, phone: Optional[str] = None):
        filters = {"code": code, "used": False}
        if email: filters["email"] = email
        if phone: filters["phone"] = phone
        
        print(f"[AUTH] Confirmando código: {code} para {email or phone}")
        v_code = await VerificationCode.find(filters).first()
        
        if not v_code:
            print("[AUTH] ❌ Código inválido ou já usado")
            raise HTTPException(status_code=400, detail="Código inválido")
        
        if datetime.utcnow() > v_code.expires_at:
            print("[AUTH] ❌ Código expirado")
            raise HTTPException(status_code=400, detail="Código expirado")
        
        # Marca o código como usado
        v_code.used = True
        await v_code.save()
        
        # Se for confirmação de conta, marca o usuário ou manager como verificado
        if email:
            user = await User.find({"email": email}).first()
            if not user:
                from modules.managers.model import Manager
                user = await Manager.find({"email": email}).first()
        else:
            user = await User.find({"phone": phone}).first()
            if not user:
                from modules.managers.model import Manager
                user = await Manager.find({"telefone": phone}).first()
            
        if user:
            print(f"[AUTH] ✅ Entidade {getattr(user, 'email', '') or getattr(user, 'phone', '')} verificada")
            user.is_verified = True
            await user.save()
        
        return {"message": "Verificação concluída com sucesso"}

    @staticmethod
    async def reset_password(email: str, code: str, new_password: str):
        print(f"[AUTH] Tentando reset de senha para: {email} com código: {code}")
        
        # Verifica o código
        filters = {"code": code, "email": email, "used": False}
        v_code = await VerificationCode.find(filters).first()
        
        if not v_code:
            print("[AUTH] ❌ Código de reset inválido")
            raise HTTPException(status_code=400, detail="Código de verificação inválido")
            
        if datetime.utcnow() > v_code.expires_at:
            print("[AUTH] ❌ Código de reset expirado")
            raise HTTPException(status_code=400, detail="Código de verificação expirado")
            
        user = await User.find({"email": email}).first()
        if not user:
            print("[AUTH] ❌ Usuário não encontrado para reset")
            raise HTTPException(status_code=404, detail="Usuário não encontrado")
        
        # Bloqueia reset para contas de login social (Google)
        if getattr(user, "auth_provider", "local") != "local":
            msg = f"Esta conta utiliza login via {user.auth_provider.capitalize()}. Por favor, use o botão de login social."
            print(f"[AUTH]  {msg}")
            raise HTTPException(
                status_code=400, 
                detail=msg
            )
        
        # Processo de reset
        user.password_hash = get_password_hash(new_password)
        user.is_verified = True # Se ele resetou a senha via email, o email é válido
        await user.save()
        
        # Invalida o código
        v_code.used = True
        await v_code.save()
        
        print(f"[AUTH] ✅ Senha alterada com sucesso para: {email}")
        return {"message": "Senha alterada com sucesso"}

    @staticmethod
    async def google_login(credential: str):
        """
        Realiza login social via Google.
        """
        try:
            # Verifica o ID Token com o Google
            id_info = id_token.verify_oauth2_token(
                credential, 
                google_requests.Request(), 
                settings.GOOGLE_CLIENT_ID
            )
            
            email = id_info.get("email")
            name = id_info.get("name")
            picture = id_info.get("picture")
            
            if not email:
                raise HTTPException(status_code=400, detail="E-mail não fornecido pelo Google")
            
            # Busca o usuário pelo e-mail
            user = await User.find({"email": email}).first()
            
            if not user:
                # Cria um novo usuário se não existir
                # Username aleatório baseado no e-mail
                base_username = email.split("@")[0].replace(".", "_")
                username = base_username
                
                # Garante username único
                counter = 1
                while await User.find({"username": username}).first():
                    username = f"{base_username}_{counter}"
                    counter += 1
                
                user = User(
                    username=username,
                    email=email,
                    full_name=name,
                    profile_pic=picture,
                    password_hash=get_password_hash(str(random.random())), # Senha aleatória (não usada no login social)
                    auth_provider="google",
                    is_verified=True, # Email do Google é considerado verificado
                    is_active=True
                )
                await user.save()
                print(f"[GOOGLE AUTH] 🆕 Novo usuário criado via Google: {email}")
            else:
                # Atualiza foto se mudou
                if picture and user.profile_pic != picture:
                    user.profile_pic = picture
                    await user.save()
                
                # Garante que está verificado
                if not user.is_verified:
                    user.is_verified = True
                    await user.save()
                
                print(f"[GOOGLE AUTH] ✅ Login realizado via Google: {email}")
            
            # Gera tokens
            return {
                "access_token": create_access_token(user.id),
                "refresh_token": create_refresh_token(user.id),
                "token_type": "bearer"
            }
            
        except ValueError as e:
            print(f"[GOOGLE AUTH] ❌ Erro de validação: {str(e)}")
            raise HTTPException(status_code=401, detail="Token do Google inválido")
        except Exception as e:
            print(f"[GOOGLE AUTH] ❌ Erro inesperado: {str(e)}")
            raise HTTPException(status_code=500, detail="Erro ao processar login com Google")

auth_service = AuthService()
