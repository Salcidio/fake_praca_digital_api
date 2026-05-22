import httpx
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from core.config import settings


TOKEN_AUTH = "https://login.microsoftonline.com/appypaydev.onmicrosoft.com/oauth2/token"
API_BASE_URL = settings.APPY_PAY_API_URL or "https://gwy-api-tst.appypay.co.ao/v2.0"
RESOURCE = "2aed7612-de64-46b5-9e59-1f48f8902d14"


class AppyPayClient:
    """Cliente para integrar com a API da AppyPay (OAuth2 client_credentials)."""

    def __init__(self):
        self.base_url = API_BASE_URL
        self._token: Optional[str] = None
        self._token_expires_at: Optional[datetime] = None

    async def _authenticate(self) -> str:
        """Obtem um access_token via client_credentials grant."""
        print(f"[APPYPAY] Autenticando com client_id={settings.APPY_PAY_CLIENT_ID}")
        print(f"[APPYPAY] Token URL: {TOKEN_AUTH}")
        print(f"[APPYPAY] Resource: {RESOURCE}")

        form_data = {
            "grant_type": "client_credentials",
            "client_id": settings.APPY_PAY_CLIENT_ID,
            "client_secret": settings.APPY_PAY_SECRET_KEY,
            "resource": RESOURCE,
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                TOKEN_AUTH,
                data=form_data,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )

            print(f"[APPYPAY] Auth response status: {response.status_code}")

            if response.status_code != 200:
                print(f"[APPYPAY] Auth ERRO - Body: {response.text}")
                response.raise_for_status()

            data = response.json()

        self._token = data.get("access_token")
        expires_in = data.get("expires_in", 3600)
        self._token_expires_at = datetime.utcnow() + timedelta(seconds=int(expires_in) - 60)

        print(f"[APPYPAY] Token obtido com sucesso. Expira em {expires_in}s")
        return self._token

    async def _get_token(self) -> str:
        """Retorna um token valido, renovando se necessario."""
        if self._token and self._token_expires_at and datetime.utcnow() < self._token_expires_at:
            print("[APPYPAY] Usando token em cache (ainda valido)")
            return self._token
        print("[APPYPAY] Token expirado ou inexistente, renovando...")
        return await self._authenticate()

    async def create_charge(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Cria uma nova cobranca (charge) na AppyPay."""
        token = await self._get_token()
        url = f"{self.base_url}/charges"

        print(f"[APPYPAY] Criando charge em: {url}")
        print(f"[APPYPAY] Payload: {data}")
        headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=data, headers=headers)

            print(f"[APPYPAY] Charge response status: {response.status_code}")

            if response.status_code != 200 and response.status_code != 201:
                print(f"[APPYPAY] Charge ERRO - Body: {response.text}")
                response.raise_for_status()

            result = response.json()
            print(f"[APPYPAY] Charge criado com sucesso: {result}")
            return result


appypay_client = AppyPayClient()
