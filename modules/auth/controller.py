from fastapi import APIRouter, Depends, Request, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from datetime import datetime
from .schema import (
    LoginRequest, TokenResponse, RefreshRequest, 
    ResetPasswordRequest, VerifyNumberRequest, 
    VerifyMailRequest, ConfirmCodeRequest, TokenValidation,
    GoogleLoginRequest
)
from .service import auth_service
from modules.users.service import user_service
from modules.users.model import User
from modules.users.schema import UserResponse, UserCreate
from api.v1.deps import get_current_user, get_current_user_id

router = APIRouter()

@router.post("/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def signup(data: UserCreate, request: Request):
    """
    Cria uma nova conta de usuário e retorna tokens para login automático.
    """
    # Verifica se username já existe
    existing_username = await user_service.get_by_username(data.username)
    if existing_username:
        raise HTTPException(
            status_code=409,
            detail="Username já está em uso."
        )
    
    # Verifica se email já existe
    existing_email = await user_service.get_by_email(data.email)
    if existing_email:
        raise HTTPException(
            status_code=409,
            detail="Email já está em uso."
        )
    
    # Cria o usuário
    new_user = await user_service.create_user(data.dict())
    
    # Gera tokens para login automático
    from core.security import create_access_token, create_refresh_token
    
    # Captura IP para registro de login
    x_forwarded_for = request.headers.get("x-forwarded-for")
    if x_forwarded_for:
        client_ip = x_forwarded_for.split(",")[0].strip()
    else:
        client_ip = request.headers.get("x-real-ip") or (request.client.host if request.client else None)
    # Atualiza last_login e cria registro de login
    new_user.last_login = datetime.utcnow()
    await new_user.save()
    
    from modules.users.model import LoginRecord
    login_record = LoginRecord(user_id=new_user.id, ip_address=client_ip)
    await login_record.save()
    
    return {
        "access_token": create_access_token(new_user.id),
        "refresh_token": create_refresh_token(new_user.id),
        "token_type": "bearer"
    }

@router.post("/login", response_model=TokenResponse)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    request: Request = None
):
    """
    Login com email ou telefone.
    
    - **username**: Email ou número de telefone
    - **password**: Senha do usuário
    
    Retorna um bearer token que deve ser usado no botão 'Authorize' do Swagger.
    """
    # Tenta pegar o IP real caso esteja atrás de um proxy
    x_forwarded_for = request.headers.get("x-forwarded-for") if request else None
    if x_forwarded_for:
        client_ip = x_forwarded_for.split(",")[0].strip()
        print(client_ip)
    else:
        client_ip = request.headers.get("x-real-ip") if request else None
        if not client_ip and request and request.client:
            client_ip = request.client.host
        print(client_ip)
    
    return await auth_service.authenticate(form_data.username, form_data.password, ip_address=client_ip)

@router.post("/refresh", response_model=TokenResponse)
async def refresh(data: RefreshRequest):
    return await auth_service.refresh_token(data.refresh_token)

@router.post("/google", response_model=TokenResponse)
async def google_login(data: GoogleLoginRequest):
    """
    Login social com Google.
    - **credential**: O ID Token JWT retornado pelo Google Identity Services no front-end.
    """
    return await auth_service.google_login(data.credential)

@router.post("/reset-password")
async def reset_password(data: ResetPasswordRequest):
    return await auth_service.reset_password(data.email, data.code, data.new_password)

@router.post("/verify-number")
async def verify_number(data: VerifyNumberRequest):
    return await auth_service.generate_and_send_code(phone=data.phone)

@router.post("/verify-mail")
async def verify_mail(data: VerifyMailRequest):
    return await auth_service.generate_and_send_code(email=data.email)

@router.post("/confirm-numberAndMail")
async def confirm_code(data: ConfirmCodeRequest):
    return await auth_service.confirm_code(data.code, email=data.email, phone=data.phone)

# Rotas estáticas devem vir ANTES das rotas com parâmetros
@router.get("/me", response_model=UserResponse)
async def read_user_me(
    current_user: User = Depends(get_current_user)
):
    """
    Retorna o perfil do usuário autenticado.
    """
    return current_user

@router.get("/profile", response_model=dict)
async def read_user_profile(
    user_id: str = Depends(get_current_user_id)
):
    """
    Retorna o ID do usuário autenticado.
    """
    return {"user_id": user_id, "message": "Você está autenticado!"}

@router.get("/verify/username/{username}")
async def verify_username(username: str):
    exists = await user_service.get_by_username(username)
    return {"status": True if exists else False}

@router.get("/verify/email/{email}")
async def verify_email(email: str):
    exists = await user_service.get_by_email(email)
    return {"status": True if exists else False}

@router.get("/verify/telefone/{telefone}")
async def verify_telefone(telefone: str):
    exists = await user_service.get_by_phone(telefone)
    return {"status": True if exists else False}

@router.post("/validate-token")
async def validate_token(data: TokenValidation):
    """
    Valida um token JWT (usado pelo Node.js).
    """
    from core.security import decode_token
    payload = decode_token(data.token)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    
    user_id = payload.get("sub")
    # Opcional: Adicionar lógica para liveId e role se necessário no payload
    
    return {
        "valid": True, 
        "userId": user_id,
        "role": "viewer" # Ou publisher conforme lógica do app
    }

