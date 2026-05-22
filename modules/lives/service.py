from .model import Live, LiveProduct, LiveStatus, LiveMessage, LiveReaction
from modules.bancadas.model import Bancada, BancadaMember
from modules.products.model import Product
from modules.products.service import product_service
from typing import List, Optional
from datetime import datetime

class LiveService:
    @staticmethod
    async def create_live(live_data: dict, produtos: List[str] = []) -> Live:
        # Verifica se o usuário já tem uma live ativa ou criada
        existing_live = await Live.find({
            "member_id": live_data["member_id"],
            "status": {"$in": [LiveStatus.CREATED, LiveStatus.LIVE]}
        }).first()
        
        if existing_live:
            return existing_live

        live = Live(**live_data)
        await live.save()
        
        # Gera Stream Key se for modo RTMP/OBS
        if live.ingest_type in ["OBS", "RTMP", "HYBRID"]:
            import secrets
            secret = secrets.token_hex(5) # 10 chars
            live.stream_key = f"live_{live.id}_{secret}"
            await live.save()

        
        if produtos:
            for product_id in produtos:
                lp = LiveProduct(live_id=live.id, produto_id=product_id)
                await lp.save()
        
        # Auto-publicar no Story
        try:
            from modules.stories.service import story_service
            from modules.stories.model import StoryType
            
            await story_service.create_story({
                "bancada_id": live.bancada_id,
                "member_id": live.member_id,
                "story_type": StoryType.LIVE,
                "live_id": str(live.id),
                "text_content": f"Estamos em direto: {live.titulo}",
                "is_active": True
            })
        except Exception as e:
            print(f"Erro ao criar story automático para live: {e}")

        return live


    @staticmethod
    async def get_by_id(live_id: str) -> Optional[Live]:
        return await Live.find({"id": live_id}).first()

    @staticmethod   
    async def start_live(live_id: str) -> Optional[Live]:
        live = await Live.find({"id": live_id}).first()
        if not live:
            return None
        
        live.status = LiveStatus.LIVE
        live.started_at = datetime.utcnow()
        await live.save()
        
        # TODO: Notificar Live Server (Node.js) e gerar credenciais
        
        return live

    @staticmethod
    async def finish_live(live_id: str) -> Optional[Live]:
        live = await Live.find({"id": live_id}).first()
        if not live:
            return None
        
        live.status = LiveStatus.FINISHED
        live.ended_at = datetime.utcnow()
        await live.save()
        
        # Desativa os stories automáticos da live
        try:
            from modules.stories.service import story_service
            await story_service.deactivate_live_stories(str(live_id))
        except Exception as e:
            print(f"Erro ao desativar stories da live: {e}")
            
        return live

    @staticmethod
    async def list_by_bancada(bancada_id: str) -> List[Live]:
        return await Live.find({"bancada_id": bancada_id}).sort("-created_at").all()

    @staticmethod
    async def list_history(bancada_id: str) -> List[Live]:
        """
        Lista apenas lives finalizadas de uma bancada.
        """
        return await Live.find({
            "bancada_id": bancada_id,
            "status": LiveStatus.FINISHED
        }).sort("-ended_at").all()

    @staticmethod
    async def list_active() -> List[Live]:
        """
        Lista todas as lives que estão em direto (LIVE).
        """
        return await Live.find({"status": LiveStatus.LIVE}).sort("-started_at").all()

    @staticmethod
    async def get_live_products(live_id: str) -> List[Product]:
        lps = await LiveProduct.find({"live_id": live_id}).all()
        product_ids = [lp.produto_id for lp in lps]
        if not product_ids:
            return []
        
        # Busca detalhes dos produtos com populates
        products = await Product.find({"id": {"$in": product_ids}}).populate("bancada_id").populate("member_id").all()
        return await product_service._populate_members(products)


    @staticmethod
    async def add_message(live_id: str, user_id: str, content: str) -> LiveMessage:
        message = LiveMessage(live_id=live_id, user_id=user_id, content=content)
        await message.save()
        return message

    @staticmethod
    async def get_messages(live_id: str) -> List[LiveMessage]:
        return await LiveMessage.find({"live_id": live_id}).sort("created_at").all()


    @staticmethod
    async def add_reaction(live_id: str, user_id: str, count: int = 1) -> LiveReaction:
        reaction = await LiveReaction.find({
            "live_id": live_id,
            "user_id": user_id,
            "reaction_type": "STAR"
        }).first()
        
        if reaction:
            reaction.count += count
            await reaction.save()
        else:
            reaction = LiveReaction(live_id=live_id, user_id=user_id, count=count)
            await reaction.save()
        return reaction

    @staticmethod
    async def get_live_stats(live_id: str) -> dict:
        messages_count = await LiveMessage.find({"live_id": live_id}).count()
        reactions = await LiveReaction.find({"live_id": live_id}).all()
        total_stars = sum(r.count for r in reactions)

        return {
            "messages_count": messages_count,
            "total_stars": total_stars
        }

    @staticmethod
    async def populate_extra_info(live: Live) -> dict:
        """
        Prepara dados extras para a resposta (produtos, bancada info).
        """
        data = live.__dict__.copy()
        data["bancadaId"] = live.bancada_id
        data["memberId"] = live.member_id
        data["produtos"] = await live_service.get_live_products(str(live.id))
        
        # Busca info da bancada
        bancada = await Bancada.find({"id": live.bancada_id}).first()
        if bancada:
            data["bancada"] = {
                "id": str(bancada.id),
                "name": bancada.name,
                "logo": bancada.logo,
                "slug": bancada.slug
            }
        
        # Popula membro da live
        member = await BancadaMember.find({"id": live.member_id}).populate("user_id").first()
        if member:
            data["member"] = member
            
        return data


live_service = LiveService()
