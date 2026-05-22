import asyncio
import os
import sys

# Adiciona o diretório raiz ao sys.path para importar os módulos
sys.path.append(os.getcwd())

from db.session import init_db
from modules.product_categories.service import product_category_service
from modules.product_categories.model import ProductCategory
from modules.products.service import product_service
from modules.products.model import Product
from modules.system.model import SystemTask
from datetime import datetime

async def seed():
    print("Iniciando seed de categorias...")
    await init_db()
    
    # 1. Verifica se a tarefa já foi executada
    task_name = "seed_initial_categories_v1"
    task = await SystemTask.find({"task_name": task_name}).first()
    
    if task and task.status == "completed":
        print(f"Tarefa '{task_name}' já foi concluída anteriormente. Ignorando...")
        return

    if not task:
        task = SystemTask(task_name=task_name, status="pending")
        await task.save()

    try:
        categories_to_seed = [
            {"name": "Moda e Beleza", "icon": "sparkles", "description": "Roupas, calçados e cosméticos"},
            {"name": "Eletrônicos", "icon": "cpu", "description": "Gadgets, telemóveis e informática"},
            {"name": "Casa e Decoração", "icon": "home", "description": "Móveis e utensílios domésticos"},
            {"name": "Alimentos e Bebidas", "icon": "utensils", "description": "Produtos alimentares e takeaway"},
            {"name": "Serviços", "icon": "briefcase", "description": "Serviços diversos"}
        ]
        
        seeded_categories = []
        for cat_data in categories_to_seed:
            try:
                # Verifica se já existe
                existing = await ProductCategory.find({"name": cat_data["name"]}).all()
                found = next((c for c in existing if c.name == cat_data["name"]), None)
                
                if not found:
                    cat = ProductCategory(**cat_data)
                    await cat.save()
                    seeded_categories.append(cat)
                    print(f"Categoria '{cat_data['name']}' criada.")
                else:
                    seeded_categories.append(found)
                    print(f"Categoria '{cat_data['name']}' já existe.")
            except Exception as e:
                print(f"Erro ao criar categoria {cat_data['name']}: {e}")
                # Prossegue para as outras
                
        # Atribui categorias aos produtos existentes (distribuição aleatória simples)
        print("Atribuindo categorias aos produtos existentes...")
        products = await product_service.list_all()
        if products:
            import random
            for i, p in enumerate(products):
                # Se o produto já não tiver categoria
                if not getattr(p, "categoria_produto_id", None):
                    category = seeded_categories[i % len(seeded_categories)]
                    await product_service.update_product(str(p.id), {"categoria_produto_id": str(category.id)})
                    print(f"Produto '{p.nome}' atualizado para categoria '{category.name}'.")
        
        # 2. Marca como concluída
        task.status = "completed"
        task.executed_at = datetime.utcnow()
        await task.save()
        print("Seed concluído e registado com sucesso!")

    except Exception as e:
        task.status = "failed"
        task.metadata = {"error": str(e)}
        await task.save()
        print(f"Erro durante o seed: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(seed())
