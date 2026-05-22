import asyncio
import os
import sys

sys.path.append(os.getcwd())

from db.session import init_db
from modules.product_categories.model import ProductCategory

async def test():
    await init_db()
    try:
        cat = ProductCategory(name="Teste", icon="test", description="Desc")
        print("Objeto criado com sucesso")
        print(cat.__dict__)
        await cat.save()
        print("Objeto salvo com sucesso")
    except Exception as e:
        print(f"Erro: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test())
