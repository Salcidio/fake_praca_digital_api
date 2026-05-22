import httpx
import json

async def send_webhook():
    payload = {
        "id": "41e128f2-d158-49d2-8aab-3cffa2eb132b",
        "merchantTransactionId": "e117a0ce1d5a4b0",
        "amount": 9000.0,
        "responseStatus": {
            "successful": True,
            "status": "Success",
            "code": 100,
            "message": "Obrigado! O seu pagamento foi registado com Sucesso.",
            "source": "GPO",
            "sourceDetails": {
                "attempt": 1,
                "type": "NONE",
                "code": "NONE",
                "message": "OK"
            }
        }
    }
    
    url = "http://127.0.0.1:8000/api/v1/appypay/webhook"
    
    async with httpx.AsyncClient() as client:
        try:
            print(f"A enviar POST para {url}...")
            response = await client.post(url, json=payload, timeout=10.0)
            print(f"Status: {response.status_code}")
            print(f"Resposta: {response.text}")
        except Exception as e:
            print("Erro na ligação:", e)

if __name__ == "__main__":
    import asyncio
    asyncio.run(send_webhook())
