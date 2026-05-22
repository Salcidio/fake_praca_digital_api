import asyncio
import os
import sys

# Adicionar diretorio atual ao path
sys.path.append(os.getcwd())

async def test_confirm():
    # Inicializar a BD (tabernacle usa inicializacao no main ou num setup)
    # Vamos importar o modulo e tentar rodar
    try:
        from main import app
        # Simular a inicializacao de base de dados se necessario
        from modules.wallets.service import user_wallet_service
        
        print("A tentar confirmar pagamento com referencia e117a0ce1d5a4b0...")
        res = await user_wallet_service.confirm_appypay_payment(
            merchant_tx_id="e117a0ce1d5a4b0",
            status="success"
        )
        print("SUCESSO:", res)
    except Exception as e:
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_confirm())
