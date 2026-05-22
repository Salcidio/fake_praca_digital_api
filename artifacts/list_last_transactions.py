from datetime import datetime
import asyncio
import os
import sys

sys.path.append(os.getcwd())

async def list_transactions():
    from db.session import init_db
    await init_db()
    
    from modules.wallets.model import Transaction
    
    # Obter as últimas 5 transações ordenadas pela data de criação decrescente
    txs = await Transaction.find().all()
    # Como o tabernacle pode não suportar sort direto na query, ordenamos em Python
    txs_sorted = sorted(txs, key=lambda x: getattr(x, 'created_at', None) or datetime.min, reverse=True)
    
    print("=== ÚLTIMAS TRANSAÇÕES REGISTADAS ===")
    for tx in txs_sorted[:5]:
        print(f"- ID: {tx.id}")
        print(f"  Tipo: {tx.tipo} | Origem: {tx.origem}")
        print(f"  Valor: {tx.valor} AOA")
        print(f"  Antes: {tx.saldo_antes} | Depois: {tx.saldo_depois}")
        print(f"  Descrição: {tx.descricao}")
        print(f"  Referência ID: {tx.referencia_id}")
        print(f"  Data: {tx.created_at}")
        print("-" * 40)

if __name__ == "__main__":
    asyncio.run(list_transactions())
