import asyncio
import os
import sys
from datetime import datetime

sys.path.append(os.getcwd())

from modules.product_categories.model import ProductCategory

def test_pydantic():
    print("Testando criação direta...")
    try:
        # Tenta criar com o mínimo
        cat = ProductCategory(name="Teste Debug")
        print("Criado com sucesso!")
    except Exception as e:
        print(f"Tipo do erro: {type(e)}")
        print(f"Mensagem: {e}")
        if hasattr(e, "errors"):
            print("Erros detalhados:")
            for err in e.errors():
                print(err)

if __name__ == "__main__":
    test_pydantic()
