import asyncio
import os
import sys

sys.path.append(os.getcwd())

from db.session import init_db
from modules.products.model import Product

async def debug_products():
    await init_db()
    print("Listando produtos...")
    # Tenta buscar todos
    try:
        # Busca sem validação imediata se possível, ou um por um
        # Em tabernacleorm, .find().all() valida ao converter para objeto
        # Vamos tentar um por um usando o cursor se disponível ou pular erros
        from tabernacleorm import get_db
        db_instance = get_db()
        collection = db_instance.get_collection("products")
        cursor = collection.find({})
        
        count = 0
        async for doc in cursor:
            count += 1
            try:
                p = Product(**doc)
                # print(f"Produto {count} OK: {p.nome}")
            except Exception as e:
                print(f"Produto {count} FALHOU (ID: {doc.get('_id', doc.get('id'))})")
                print(f"Erro: {e}")
                print(f"Dados: {doc}")
                # break # Mostra só o primeiro erro
        print(f"Total processado: {count}")
                
    except Exception as e:
        print(f"Erro geral: {e}")

if __name__ == "__main__":
    asyncio.run(debug_products())
