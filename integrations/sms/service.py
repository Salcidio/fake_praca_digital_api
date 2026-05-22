import httpx
from core.config import settings

class SMSService:
    def __init__(self):
        self.base_url = 'https://app.smshubangola.com/api/'
        self.auth_id = settings.SMSHUB_AUTH_ID
        self.secret_key = settings.SMSHUB_SECRET_KEY

    async def send_sms(self, phone: str, message: str):
        """
        Envia mensagem SMS usando a API do SMSHub.ao de forma assíncrona.
        """
        # Se não houver credenciais, apenas loga (modo dev)
        if not self.auth_id or not self.secret_key:
            print(f"--- MODO DESENVOLVIMENTO: SMS para {phone} ---")
            print(f"Mensagem: {message}")
            return

        async with httpx.AsyncClient() as client:
            # 1. Autenticação
            auth_data = {
                'authId': self.auth_id,
                'secretKey': self.secret_key
            }
            
            try:
                auth_resp = await client.post(f'{self.base_url}authentication', json=auth_data)
                auth_json = auth_resp.json()
                
                if 'data' in auth_json:
                    auth_token = auth_json['data'].get('authToken')
                    
                    # 2. Envio do SMS
                    headers = {
                        'accessToken': str(auth_token),
                        'Content-Type': 'application/json'
                    }
                    
                    sms_data = {
                        'contactNo': [phone],
                        'message': message
                    }
                    
                    send_resp = await client.post(f'{self.base_url}sendsms', json=sms_data, headers=headers)
                    print(send_resp.text)
                    if send_resp.text == 'Oops, SMS wallet is low':
                        print(f"ERRO: Carteira SMS vazia no SMSHub.ao")
                    else:
                        print(f"SMS enviado com sucesso para {phone}")
                else:
                    print(f"ERRO: Falha na autenticação com SMSHub.ao")
            
            except Exception as e:
                print(f"ERRO ao enviar SMS: {str(e)}")

sms_service = SMSService()
