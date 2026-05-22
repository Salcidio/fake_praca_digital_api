from .model import Product
from typing import List, Optional
from datetime import datetime

class ProductService:
    @staticmethod
    async def create_product(product_data: dict) -> Product:
        product = Product(**product_data)
        if not getattr(product, "created_at", None):
            product.created_at = datetime.utcnow()
        if not getattr(product, "updated_at", None):
            product.updated_at = datetime.utcnow()
        await product.save()
        return product

    @staticmethod
    async def _populate_bancadas(products: List[Product]):
        if not products:
            return products
        
        from modules.bancadas.model import Bancada
        # Coleta IDs de bancadas que ainda não foram populadas
        bancada_ids = list(set([p.bancada_id for p in products if isinstance(p.bancada_id, str)]))
        
        if bancada_ids:
            bancadas = await Bancada.find({"id": {"$in": bancada_ids}}).all()
            bancada_map = {str(b.id): b for b in bancadas}
            
            for p in products:
                b_id = str(p.bancada_id.id if hasattr(p.bancada_id, "id") else p.bancada_id)
                if b_id in bancada_map:
                    p.bancada_id = bancada_map[b_id]
        return products

    @staticmethod
    async def _populate_members(products: List[Product]):
        if not products:
            return products
        
        from modules.bancadas.model import BancadaMember
        # Collect member instances that were already populated by tabernacleorm
        members_to_fully_populate = [p.member_id for p in products if isinstance(p.member_id, BancadaMember)]
        
        if members_to_fully_populate:
            member_ids = [m.id for m in members_to_fully_populate]
            # Fetch members with user_id populated
            fully_populated_members = await BancadaMember.find({"id": {"$in": member_ids}}).populate("user_id").all()
            member_map = {m.idBase if hasattr(m, "idBase") else m.id: m for m in fully_populated_members}
            
            for p in products:
                m_id = p.member_id.id if hasattr(p.member_id, "id") else p.member_id
                if str(m_id) in member_map:
                    p.member_id = member_map[str(m_id)]
        return products

    @staticmethod
    async def get_by_id(product_id: str) -> Optional[Product]:
        product = await Product.find({"id": product_id}).populate("bancada_id").populate("member_id").first()
        if product:
            await ProductService._populate_members([product])
        return product

    @staticmethod
    async def list_by_bancada(bancada_id: str) -> List[Product]:
        products = await Product.find({"bancada_id": bancada_id}).populate("bancada_id").populate("member_id").all()
        return await ProductService._populate_members(products)

    @staticmethod
    async def list_all(filters: dict = None, page: int = 1, size: int = 10) -> dict:
        skip = (page - 1) * size
        limit = size
        
        # Busca total para metadados
        total = await Product.find(filters or {}).count()
        
        # Busca paginada
        products = await Product.find(filters or {}).skip(skip).limit(limit).populate("bancada_id").populate("member_id").sort("-created_at").all()
        
        items = await ProductService._populate_members(products)
        has_more = (skip + len(items)) < total
        
        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "has_more": has_more
        }

    @staticmethod
    async def update_product(product_id: str, update_data: dict) -> Optional[Product]:
        product = await Product.find({"id": product_id}).first()
        if not product:
            return None
        
        for key, value in update_data.items():
            if value is not None:
                setattr(product, key, value)
        
        product.updated_at = datetime.utcnow()
        await product.save()
        return product

    @staticmethod
    async def delete_product(product_id: str) -> bool:
        product = await Product.find({"id": product_id}).first()
        if not product:
            return False
        await product.delete()
        return True

    @staticmethod
    async def share_product(produto_id: str, target_bancada_id: str, target_member_id: str) -> Product:
        """
        Repartilha um produto para outra bancada (afiliação).
        - O produto clonado tem bancada_id = target_bancada_id
        - bancada_owner_id aponta para a bancada original dona do produto
        """
        from fastapi import HTTPException
        original = await Product.find({"id": produto_id}).first()
        if not original:
            raise HTTPException(status_code=404, detail="Produto não encontrado.")

        if not original.percentagem_afiliacao or original.percentagem_afiliacao <= 0:
            raise HTTPException(
                status_code=400,
                detail="Este produto não está disponível para afiliação (percentagem_afiliacao = 0)."
            )

        # A bancada dona é sempre a bancada original (ou a bancada_owner_id se já for uma cópia)
        original_owner = original.bancada_owner_id or str(
            original.bancada_id.id if hasattr(original.bancada_id, "id") else original.bancada_id
        )

        shared = Product(
            bancada_id=target_bancada_id,
            nome=original.nome,
            preco=original.preco,
            modo_venda=original.modo_venda,
            disponivel_ate=original.disponivel_ate,
            quantidade_lote=original.quantidade_lote,
            status=original.status,
            member_id=target_member_id,
            descricao=original.descricao,
            media=list(original.media or []),
            percentagem_afiliacao=original.percentagem_afiliacao,
            bancada_owner_id=original_owner,
            parent_id=str(original.id),
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        await shared.save()

        # Notificar o dono original que o produto foi repartilhado (afiliado)
        from modules.notifications.service import notification_service
        from modules.bancadas.service import bancada_service
        
        original_bancada = await bancada_service.get_by_id(original_owner)
        target_bancada = await bancada_service.get_by_id(target_bancada_id)
        
        if original_bancada and target_bancada:
            await notification_service.create_notification({
                "user_id": original_bancada.owner_id,
                "titulo": "Novo Afiliado! 🚀",
                "descricao": f"A bancada '{target_bancada.name}' começou a promover o seu produto '{original.nome}'.",
                "type": "affiliation",
                "payload": {
                    "original_product_id": produto_id,
                    "shared_product_id": str(shared.id),
                    "target_bancada_id": target_bancada_id,
                    "target_bancada_name": target_bancada.name
                }
            })

        return shared

    @staticmethod
    async def list_affiliates(product_id: str) -> List[Product]:
        """
        Lista todos os produtos que são cópias (afiliados) de um produto original.
        """
        products = await Product.find({"parent_id": product_id}).populate("bancada_id").populate("member_id").all()
        return await ProductService._populate_members(products)

product_service = ProductService()
