import asyncio
import os
import sys

sys.path.append(os.getcwd())

async def monitor_topup():
    from db.session import init_db
    await init_db()
    
    from modules.wallets.service import user_wallet_service
    from modules.wallets.model import UserWallet
    
    user_id = "696502980ad6188be2a3efff"
    payment_method = "GPO_96E88264-B7E3-4C48-8ED6-272C4570C532"
    valor_topup = 1000.0
    
    # 1. Obter saldo inicial
    wallet = await UserWallet.find({"user_id": user_id}).first()
    saldo_inicial = wallet.saldo if wallet else 0
    print(f"[TESTE] Saldo INICIAL da carteira: {saldo_inicial} AOA")
    
    # 2. Criar o topup
    print(f"[TESTE] A chamar create_appypay_topup para {valor_topup} AOA...")
    req = await user_wallet_service.create_appypay_topup(
        user_id=user_id,
        valor=valor_topup,
        payment_method=payment_method
    )
    print(f"[TESTE] TopUp criado com ID: {req.id}, Referência: {req.referencia}, Estado: {req.status}")
    
    # 3. Obter saldo final imediatamente a seguir à criação
    wallet_update = await UserWallet.find({"user_id": user_id}).first()
    saldo_final = wallet_update.saldo if wallet_update else 0
    print(f"[TESTE] Saldo FINAL da carteira: {saldo_final} AOA")
    
    diferenca = saldo_final - saldo_inicial
    print(f"[TESTE] Diferença de saldo detetada: {diferenca} AOA")
    if diferenca > 0:
        print("[ALERTA] O saldo AUMENTOU durante a criação do topup!")
    else:
        print("[OK] O saldo manteve-se INALTERADO na criação do topup.")

if __name__ == "__main__":
    asyncio.run(monitor_topup())
