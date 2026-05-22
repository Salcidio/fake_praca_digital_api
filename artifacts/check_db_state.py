import asyncio
import os
import sys

sys.path.append(os.getcwd())

async def check_db():
    from db.session import init_db
    # Ligar a BD
    await init_db()
    
    from modules.wallets.model import TopUpRequest, UserWallet
    
    tx_id = "ea9fd5ac3e394e4"
    print(f"=== DIAGNÓSTICO DE BASE DE DADOS ===")
    
    # 1. Procurar o pedido de topup
    req = await TopUpRequest.find({"referencia": tx_id}).first()
    if req:
        print(f"TopUpRequest encontrado:")
        print(f"  - ID: {req.id}")
        print(f"  - Valor: {req.valor} AOA")
        print(f"  - Estado: {req.status}")
        print(f"  - Wallet ID: {req.wallet_id}")
        print(f"  - User ID: {req.user_id}")
        
        # 2. Procurar a carteira correspondente
        wallet = await UserWallet.find({"id": req.wallet_id}).first()
        if not wallet:
            # Tentar por user_id se id falhar
            wallet = await UserWallet.find({"user_id": req.user_id}).first()
            
        if wallet:
            print(f"\nUserWallet encontrada:")
            print(f"  - ID: {wallet.id}")
            print(f"  - Saldo Atual: {wallet.saldo} AOA")
        else:
            print("\nCarteira correspondente NÃO encontrada na base de dados.")
    else:
        print(f"TopUpRequest com referência {tx_id} NÃO encontrado.")

if __name__ == "__main__":
    asyncio.run(check_db())
