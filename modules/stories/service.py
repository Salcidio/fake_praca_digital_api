from .model import Story
from typing import List, Optional
from datetime import datetime, timedelta

class StoryService:
    @staticmethod
    async def create_story(story_data: dict) -> Story:
        from modules.bancadas.model import Bancada
        
        # Verificar se a bancada existe
        bancada = await Bancada.find({"id": story_data.get("bancada_id")}).first()
        if not bancada:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail="Bancada não encontrada")

        story = Story(**story_data)
        
        if not story.expires_at:
            # Expira em 24 horas por padrão
            story.expires_at = datetime.utcnow() + timedelta(hours=24)
        if not getattr(story, "created_at", None):
            story.created_at = datetime.utcnow()
        await story.save()
        # Retorna o objeto populado
        return await StoryService.get_by_id(story.id)

    @staticmethod
    async def _populate_members(stories: List[Story]):
        if not stories:
            return stories
        
        from modules.bancadas.model import BancadaMember
        # Collect member instances that were already populated by tabernacleorm
        members_to_fully_populate = [s.member_id for s in stories if isinstance(s.member_id, BancadaMember)]
        
        if members_to_fully_populate:
            member_ids = [m.id for m in members_to_fully_populate]
            # Fetch members with user_id populated
            fully_populated_members = await BancadaMember.find({"id": {"$in": member_ids}}).populate("user_id").all()
            member_map = {m.idBase if hasattr(m, "idBase") else m.id: m for m in fully_populated_members}
            
            for s in stories:
                m_id = s.member_id.id if hasattr(s.member_id, "id") else s.member_id
                if str(m_id) in member_map:
                    s.member_id = member_map[str(m_id)]
        return stories

    @staticmethod
    async def get_by_id(story_id: str) -> Optional[Story]:
        story = await Story.find({"id": story_id}).populate("bancada_id").populate("member_id").first()
        if story:
            await StoryService._populate_members([story])
        return story

    @staticmethod
    async def list_active_by_bancada(bancada_id: str) -> List[Story]:
        now = datetime.utcnow()
        stories = await Story.find({
            "bancada_id": bancada_id,
            "is_active": True,
            "$or": [
                {"expires_at": {"$gt": now}},
                {"expires_at": None}
            ]
        }).populate("bancada_id").populate("member_id").all()
        return await StoryService._populate_members(stories)

    @staticmethod
    async def list_all_by_bancada(bancada_id: str) -> List[Story]:
        stories = await Story.find({
            "bancada_id": bancada_id
        }).populate("bancada_id").populate("member_id").all()
        return await StoryService._populate_members(stories)

    @staticmethod
    async def increment_view(story_id: str):
        story = await Story.find({"id": story_id}).first()
        if story:
            story.view_count += 1
            await story.save()

    @staticmethod
    async def toggle_star(story_id: str, user_id: str) -> bool:
        story = await Story.find({"id": story_id}).populate("bancada_id").first()
        if not story:
            return False
            
        if not hasattr(story, "stars") or story.stars is None:
            story.stars = []
            
        added_star = False
        if user_id in story.stars:
            story.stars.remove(user_id)
        else:
            story.stars.append(user_id)
            added_star = True
            
        await story.save()
        
        # Enviar Notificação apenas se tivermos adicionado o star e o dono da bancada não for o próprio
        if added_star:
            try:
                from modules.users.model import User
                from modules.notifications.service import notification_service
                from modules.bancadas.model import Bancada
                
                user = await User.find({"id": user_id}).first()
                
                # Garantir que temos o objeto bancada
                bancada = story.bancada_id
                if isinstance(bancada, str):
                    bancada = await Bancada.find({"id": bancada}).first()
                
                if user and bancada:
                    # Garantir que o owner existe para notificar
                    bancada_owner_id = getattr(bancada, "owner_id", None)
                    if bancada_owner_id and str(bancada_owner_id) != str(user_id):
                        msg = f"🌟 {getattr(user, 'full_name', 'Um utilizador')} gostou do teu story!"
                        await notification_service.create_notification({
                            "user_id": str(bancada_owner_id),
                            "titulo": "Novo Star no Story",
                            "descricao": msg,
                            "type": "STORY_STAR",
                            "payload": {"story_id": str(story.id)}
                        })
            except Exception as e:
                print(f"Erro ao enviar notificação de star: {e}")
        
        return True


    @staticmethod
    async def _populate_bancadas(stories: List[Story]):
        if not stories:
            return stories
        
        from modules.bancadas.model import Bancada
        # Coleta IDs de bancadas que ainda não foram populadas
        bancada_ids = list(set([s.bancada_id for s in stories if isinstance(s.bancada_id, str)]))
        
        if bancada_ids:
            bancadas = await Bancada.find({"id": {"$in": bancada_ids}}).all()
            bancada_map = {str(b.id): b for b in bancadas}
            
            for s in stories:
                b_id = str(s.bancada_id.id if hasattr(s.bancada_id, "id") else s.bancada_id)
                if b_id in bancada_map:
                    s.bancada_id = bancada_map[b_id]
        return stories

    @staticmethod
    async def list_all_active_grouped() -> List[dict]:
        """
        Lista todos os stories ativos de todas as bancadas, agrupados.
        Retorno: [{"Bancada": {..., "stories": [...]}}]
        """
        now = datetime.utcnow()
        stories = await Story.find({
            "is_active": True,
            "$or": [
                {"expires_at": {"$gt": now}},
                {"expires_at": None}
            ]
        }).all()
        
        # Popula relações manualmente para garantir que nomes e slugs apareçam corretamente
        await StoryService._populate_bancadas(stories)
        await StoryService._populate_members(stories)
        
        # Agrupamento
        grouped = {}
        for s in stories:
            # Pega o objeto bancada
            b = s.bancada_id
            
            # Se for string, a população falhou por algum motivo
            if not b or isinstance(b, str):
                print(f"CRITICAL: Bancada {b} não populada para story {s.id}")
                continue
            
            # SÓ retorna se a bancada estiver ativa
            if hasattr(b, "is_active") and not b.is_active:
                continue
            
            # Garante que temos o ID da bancada como string
            b_id = str(b.id if hasattr(b, "id") else b)
            
            if b_id not in grouped:
                # Vamos tentar acessar as propriedades diretamente
                try:
                    name = b.name
                    slug = b.slug
                    logo = b.logo
                except AttributeError:
                    # Se não for um objeto com esses atributos, tenta ver se é um dict
                    if isinstance(b, dict):
                        name = b.get("name", "Bancada (dict)")
                        slug = b.get("slug", "")
                        logo = b.get("logo")
                    else:
                        name = "Bancada (unknown type)"
                        slug = ""
                        logo = None

                print(f"DEBUG: Agrupando bancada {b_id} -> Nome Real: {name}")
                
                grouped[b_id] = {
                    "Bancada": {
                        "id": b_id,
                        "name": name,
                        "slug": slug,
                        "logo": logo,
                        "stories": []
                    }
                }
            
            # Adiciona o story à lista
            grouped[b_id]["Bancada"]["stories"].append(s)
            
        return list(grouped.values())

    @staticmethod
    async def delete_story(story_id: str) -> bool:
        story = await Story.find({"id": story_id}).first()
        if not story:
            return False
        await story.delete()
        return True

    @staticmethod
    async def deactivate_live_stories(live_id: str):
        """
        Desativa todos os stories vinculados a uma live específica quando ela termina.
        """
        stories = await Story.find({"live_id": live_id, "is_active": True}).all()
        for story in stories:
            story.is_active = False
            await story.save()
        return True

story_service = StoryService()
