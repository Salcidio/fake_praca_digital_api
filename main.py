from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.gzip import GZipMiddleware
from core.config import settings
from db.session import init_db
from api.v1.router import api_router
from fastapi.staticfiles import StaticFiles
from fastapi import WebSocket, WebSocketDisconnect
from core.socket_manager import manager
import os

def get_application() -> FastAPI:
    application = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        description="""
        ### Praça Digital API - Novas Atualizações
        
        **Módulos Adicionados/Atualizados:**
        - **Wishlist:** Validação de duplicidade e população avançada de dados.
        - **User Addresses:** Gestão de múltiplos endereços de entrega com campo 'default'.
        - **Bancada Finance:** 
            - Carteira com número de cartão único de 16 dígitos.
            - Métodos de levantamento (coordenadas bancárias).
            - Fluxo de pedidos de saque (Withdrawal Requests) com aprovação admin.
        - **Produtos:** Sistema de avaliação (1-5 estrelas) e contador de vendas.
        - **Delivery:** Novo sistema de registro de entregadores.
        - **Analytics:** Registro de visitas únicas diárias por usuário/bancada.
        - **Media:** Conversão automática de formatos de vídeo não suportados (AVI, HEIC, etc).
        """,
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        swagger_ui_parameters={"persistAuthorization": True}
    )

    # Configuração de Segurança para o Swagger
    application.openapi_schema = None # Reset schema to regenerate with security
    
    def custom_openapi():
        if application.openapi_schema:
            return application.openapi_schema
        openapi_schema = application.openapi_schema if application.openapi_schema else {} # Fallback
        # Actually, standard way is to modify the dict after generation
        return openapi_schema

    # Definir o componente de segurança no Swagger
    @application.on_event("startup")
    async def configure_swagger_security():
        # FastAPI handles this better via dependencies, but for the "Authorize" button:
        if application.openapi_schema:
            return
        
        # We'll use a more direct approach by overriding the openapi method if needed,
        # but usually, just adding it to the routes is enough for FastAPI to detect it.
        # Since our routes will use Depends(oauth2_scheme), FastAPI will add it automatically.
        pass

    # Configuração de CORS
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Compressão GZIP (70-90% redução no tamanho de resposta) Melhorar
    application.add_middleware(GZipMiddleware, minimum_size=1000)

    # Inicializa DB TABERNACLE ORM
    @application.on_event("startup")
    async def startup_event():
        await init_db()

    @application.on_event("shutdown")
    async def shutdown_event():
        from integrations.olap.service import OLAPService
        await OLAPService.close()

    
    # Monta arquivos estáticos para UI de demonstração
    if not os.path.exists("static"):
        os.makedirs("static")
    application.mount("/static", StaticFiles(directory="static"), name="static")

    # Inclui as rotas
    application.include_router(api_router, prefix=settings.API_V1_STR)

    return application

app = get_application()

@app.get("/")
async def root():
    return {"message": "Welcome to Praca Digital API", "docs": "/docs"}

@app.websocket("/ws/chat/{chat_id}")
async def websocket_endpoint(websocket: WebSocket, chat_id: str):
    await manager.connect(websocket, chat_id)
    try:
        while True:
            # Recebe mensagens textuais do cliente (caso enviem algo via frontend)
            # Geralmente as envia pela API REST para gravar no BD e difunde por aqui.
            data = await websocket.receive_text()
            # Opcional: Apenas fazer echo de volta ou ignore se usar a REST API apenas para envio
            # await manager.broadcast_to_chat(chat_id, {"raw": data})
    except WebSocketDisconnect:
        manager.disconnect(websocket, chat_id)

