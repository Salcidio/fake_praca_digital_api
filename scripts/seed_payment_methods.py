import asyncio
import os
import sys
from datetime import datetime

# Adicionar o diretório raiz ao path para importar os módulos
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from db.session import init_db
from modules.wallets.model import PaymentMethod

async def seed_payment_methods():
    print("Iniciando seed de metodos de pagamento...")
    await init_db()
    
    methods = [
        {
            "titulo": "Referência Multicaixa",
            "payment_key": "MULTICAIXA",
            "logo_url": "https://api.pracadgt.com/static/logos/multicaixa.png",
            "is_active": True
        },
        {
            "titulo": "Appy Pocket",
            "payment_key": "APP_POCKET",
            "logo_url": "https://api.pracadgt.com/static/logos/appypocket.png",
            "is_active": True
        },
        {
            "titulo": "Cartão de Crédito/Débito",
            "payment_key": "CREDIT_CARD",
            "logo_url": "https://api.pracadgt.com/static/logos/visa_mastercard.png",
            "is_active": True
        }
    ]
    
    for m in methods:
        # Verificar se já existe
        existing = await PaymentMethod.find({"payment_key": m["payment_key"]}).first()
        if existing:
            print(f"Metodo '{m['payment_key']}' ja existe. Ignorando...")
            continue
            
        pm = PaymentMethod(
            titulo=m["titulo"],
            payment_key=m["payment_key"],
            logo_url=m["logo_url"],
            is_active=m["is_active"],
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        await pm.save()
        print(f"Metodo '{m['titulo']}' ({m['payment_key']}) criado com sucesso.")

    print("Seed concluido!")

if __name__ == "__main__":
    asyncio.run(seed_payment_methods())
