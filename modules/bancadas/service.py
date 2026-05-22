import re
import unicodedata
from .model import Bancada, BancadaMember, Category, BancadaAddress, BancadaFollow,BancadaInvitation,BancadaDeliveryPerson
from typing import List, Optional
from datetime import datetime

class BancadaService:
    @staticmethod
    def _normalize_slug(name: str) -> str:
        # Remove acentos e caracteres especiais, converte para minúsculas
        nfkd_form = unicodedata.normalize('NFKD', name)
        text = "".join([c for c in nfkd_form if not unicodedata.combining(c)])
        text = re.sub(r'[^\w\s-]', '', text).strip().lower()
        text = re.sub(r'[-\s]+', '', text) # Remove espaços e traços para ficar colado
        return f"@{text}"

    @staticmethod
    async def create_bancada(data: dict, owner_id: str) -> Bancada:
        """
        Cria uma nova bancada, gerando o slug automaticamente.
        """
        if not data.get("slug"):
            data["slug"] = BancadaService._normalize_slug(data["name"])
        elif not data["slug"].startswith("@"):
            data["slug"] = f"@{data['slug']}"
            
        # Garante unicidade do slug
        existing = await Bancada.find({"slug": data["slug"]}).first()
        if existing:
            # Se já existir, adiciona um sufixo aleatório ou incremental (simplificado aqui)
            data["slug"] = f"{data['slug']}{int(datetime.now().timestamp())}"

        # Define o owner_id
        data["owner_id"] = owner_id

        bancada = Bancada(**data)
        await bancada.save()
        
        # Cria o vínculo de OWNER
        member = BancadaMember(
            bancada_id=bancada.id,
            user_id=owner_id,
            role="OWNER"
        )
        await member.save()
        
        return bancada

    @staticmethod
    async def create_category(data: dict) -> Category:
        category = Category(**data)
        await category.save()
        return category

    @staticmethod
    async def list_categories() -> List[Category]:
        return await Category.find({"is_active": True})

    @staticmethod
    async def add_address(bancada_id: str, data: dict) -> BancadaAddress:
        address = BancadaAddress(bancada_id=bancada_id, **data)
        await address.save()
        return address

    @staticmethod
    async def list_addresses(bancada_id: str) -> List[BancadaAddress]:
        return await BancadaAddress.find({"bancada_id": bancada_id})

    @staticmethod
    async def get_by_id(bancada_id: str) -> Optional[Bancada]:
        return await Bancada.find({"id": bancada_id}).first()

    @staticmethod
    async def get_by_slug(slug: str) -> Optional[Bancada]:
        return await Bancada.find({"slug": slug}).first()

    @staticmethod
    async def list_bancadas(filters: dict = None) -> List[Bancada]:
        return await Bancada.find(filters or {})

    @staticmethod
    async def update_bancada(bancada_id: str, data: dict) -> Optional[Bancada]:
        bancada = await Bancada.find({"id": bancada_id}).first()
        if not bancada:
            return None
        
        for key, value in data.items():
            if value is not None:
                setattr(bancada, key, value)
        
        await bancada.save()
        return bancada

    @staticmethod
    async def add_member(bancada_id: str, user_id: str, role: str = "MEMBER") -> BancadaMember:
        member = BancadaMember(
            bancada_id=bancada_id,
            user_id=user_id,
            role=role
        )
        await member.save()
        return member

    @staticmethod
    async def get_user_role(bancada_id: str, user_id: str) -> Optional[str]:
        member = await BancadaMember.find({
            "bancada_id": bancada_id,
            "user_id": user_id
        }).first()
        return member.role if member else None

    @staticmethod
    async def get_user_bancadas(user_id: str) -> List[dict]:
        """
        Retorna todas as bancadas associadas ao usuário com suas respectivas roles.
        """
        # Busca todos os vínculos do usuário
        memberships = await BancadaMember.find({"user_id": user_id})
        
        result = []
        for membership in memberships:
            bancada = await Bancada.find({"id": membership.bancada_id}).first()
            if bancada:
                result.append({
                    "bancada": bancada,
                    "role": membership.role
                })
        
        return result

    @staticmethod
    async def list_members(bancada_id: str) -> List[dict]:
        """
        Lista todos os membros de uma bancada com dados completos dos usuários.
        """
        from modules.users.model import User
        
        members = await BancadaMember.find({"bancada_id": bancada_id})
        
        result = []
        for member in members:
            # Busca o usuário completo
            user = await User.find({"id": member.user_id}).first()
            result.append({
                "id": member.id,
                "bancada_id": member.bancada_id,
                "user_id": user if user else None,
                "role": member.role,
                "created_at": member.created_at
            })
        
        return result

    @staticmethod
    async def follow_bancada(bancada_id: str, user_id: str) -> bool:
        """
        Segue uma bancada. Retorna True se seguiu com sucesso.
        """
        # Verifica se já segue
        existing = await BancadaFollow.find({
            "bancada_id": bancada_id,
            "user_id": user_id
        }).first()
        
        if existing:
            return False
            
        follow = BancadaFollow(bancada_id=bancada_id, user_id=user_id)
        print(follow)
        await follow.save()
        return True

    @staticmethod
    async def unfollow_bancada(bancada_id: str, user_id: str) -> bool:
        """
        Deixa de seguir uma bancada.
        """
        follow = await BancadaFollow.find({
            "bancada_id": bancada_id,
            "user_id": user_id
        }).first()
        
        if not follow:
            return False
            
        await follow.delete()
        return True

    @staticmethod
    async def get_followers(bancada_id: str) -> List[dict]:
        """
        Lista seguidores de uma bancada.
        """
        from modules.users.model import User
        follows = await BancadaFollow.find({"bancada_id": bancada_id})
        
        result = []
        for f in follows:
            user = await User.find({"id": f.user_id}).first()
            if user:
                result.append({
                    "user": user,
                    "followed_at": f.created_at
                })
        return result

    @staticmethod
    async def get_following(user_id: str) -> List[dict]:
        """
        Lista bancadas que o usuário segue.
        """
        follows = await BancadaFollow.find({"user_id": user_id})
        
        result = []
        for f in follows:
            bancada = await Bancada.find({"id": f.bancada_id}).first()
            if bancada:
                result.append({
                    "bancada": bancada,
                    "followed_at": f.created_at
                })
        return result

    @staticmethod
    async def is_following(bancada_id: str, user_id: str) -> bool:
        """
        Verifica se o usuário segue a bancada. Retorna True ou False.
        """
        existing = await BancadaFollow.find({
            "bancada_id": bancada_id,
            "user_id": user_id
        }).first()
        return existing is not None

    @staticmethod
    async def send_invitation(bancada_id: str, user_id: str, role: str = "MEMBER") -> dict:
        """
        Cria um convite e envia uma notificação ao usuário.
        Retorna um dict com user_id populado como objeto User.
        """
        from modules.notifications.service import notification_service
        from modules.users.model import User

        # Verifica se já existe convite pendente
        existing = await BancadaInvitation.find({
            "bancada_id": bancada_id,
            "user_id": user_id,
            "status": "PENDING"
        }).first()

        if existing:
            user_obj = await User.find({"id": existing.user_id}).first()
            return {
                "id": existing.id,
                "bancada_id": existing.bancada_id,
                "user_id": user_obj,
                "role": existing.role,
                "status": existing.status,
                "created_at": existing.created_at,
                "updated_at": existing.updated_at,
            }

        invitation = BancadaInvitation(
            bancada_id=bancada_id,
            user_id=user_id,
            role=role,
            status="PENDING"
        )
        await invitation.save()

        # Envia notificação
        bancada = await BancadaService.get_by_id(bancada_id)
        await notification_service.create_notification({
            "user_id": user_id,
            "titulo": "Convite para Bancada",
            "descricao": f"Você foi convidado para ser {role} na bancada {bancada.name}.",
            "type": "BANCADA_INVITE",
            "payload": {
                "bancada_id": bancada_id,
                "invitation_id": str(invitation.id),
                "role": role
            }
        })

        user_obj = await User.find({"id": user_id}).first()
        return {
            "id": invitation.id,
            "bancada_id": invitation.bancada_id,
            "user_id": user_obj,
            "role": invitation.role,
            "status": invitation.status,
            "created_at": invitation.created_at,
            "updated_at": invitation.updated_at,
        }

    @staticmethod
    async def accept_invitation(invitation_id: str, user_id: str) -> bool:
        """
        Aceita o convite e adiciona o usuário como membro.
        """
        invitation = await BancadaInvitation.find({"id": invitation_id, "user_id": user_id}).first()
        if not invitation or invitation.status != "PENDING":
            return False
        
        invitation.status = "ACCEPTED"
        await invitation.save()
        
        # Adiciona como membro
        await BancadaService.add_member(invitation.bancada_id, invitation.user_id, invitation.role)

        # Trigger OLAP event
        try:
            from integrations.olap.service import OLAPService
            import asyncio
            asyncio.create_task(OLAPService.track_bench_affiliate(
                user_id=str(invitation.user_id),
                bench_id=str(invitation.bancada_id)
            ))
        except Exception as e:
            # Silent catch
            pass

        return True

    @staticmethod
    async def reject_invitation(invitation_id: str, user_id: str) -> bool:
        """
        Rejeita o convite.
        """
        invitation = await BancadaInvitation.find({"id": invitation_id, "user_id": user_id}).first()
        if not invitation or invitation.status != "PENDING":
            return False
        
        invitation.status = "REJECTED"
        await invitation.save()
        return True

    @staticmethod
    async def list_user_invitations(user_id: str) -> List[dict]:
        """
        Lista todos os convites pendentes do usuário.
        Retorna lista de dicts com user_id populado como objeto User.
        """
        from modules.users.model import User

        invitations = await BancadaInvitation.find({"user_id": user_id, "status": "PENDING"}).all()
        result = []
        for inv in invitations:
            user_obj = await User.find({"id": inv.user_id}).first()
            result.append({
                "id": inv.id,
                "bancada_id": inv.bancada_id,
                "user_id": user_obj,
                "role": inv.role,
                "status": inv.status,
                "created_at": inv.created_at,
                "updated_at": inv.updated_at,
            })
        return result

    @staticmethod
    async def increment_views(bancada_id: str, user_id: Optional[str] = None):
        """
        Incrementa o contador de visitas de forma única por utilizador/dia (UTC).
        - Utilizadores autenticados: 1 visita por user_id por dia.
        - Visitantes anónimos: sem rastreio — contagem livre.
        """
        from .model import BancadaVisit
        today = datetime.utcnow().strftime("%Y-%m-%d")

        if user_id:
            # Verifica se já visitou hoje
            already_visited = await BancadaVisit.find({
                "bancada_id": bancada_id,
                "user_id": user_id,
                "visit_date": today,
            }).first()

            if already_visited:
                return  # Não conta visita repetida no mesmo dia

            # Regista a visita
            visit = BancadaVisit(
                bancada_id=bancada_id,
                user_id=user_id,
                visit_date=today,
                created_at=datetime.utcnow(),
            )
            await visit.save()

        # Incrementa o contador na bancada
        bancada = await Bancada.find({"id": bancada_id}).first()
        if bancada:
            bancada.views_count = getattr(bancada, "views_count", 0) + 1
            await bancada.save()

    @staticmethod
    async def get_bancada_metrics(bancada_id: str) -> dict:
        """
        Calcula as métricas de desempenho de uma bancada.
        """
        from modules.products.model import Product
        from modules.orders.model import Order
        
        bancada = await Bancada.find({"id": bancada_id}).first()
        if not bancada:
            return {}

        # 1. Produtos
        products_count = await Product.find({"bancada_id": bancada_id}).count()
        
        # 2. Seguidores
        followers_count = await BancadaFollow.find({"bancada_id": bancada_id}).count()
        
        # 3. Compras e Faturamento
        # Precisamos buscar pedidos que contenham itens desta bancada e estejam pagos
        orders = await Order.find({
            "status": "paid",
            "items": {"$elemMatch": {"bancada_id": bancada_id}}
        }).all()
        
        purchases_count = len(orders)
        total_revenue = 0.0
        
        for order in orders:
            for item in order.items:
                if item["bancada_id"] == bancada_id:
                    total_revenue += item["preco_unitario"] * item["quantidade"]

        return {
            "views_count": getattr(bancada, "views_count", 0),
            "products_count": products_count,
            "followers_count": followers_count,
            "purchases_count": purchases_count,
            "total_revenue": total_revenue
        }

    @staticmethod
    async def enrich_bancada(bancada: Bancada) -> dict:
        """
        Popula os dados de categoria e dono (owner) na bancada.
        """
        from modules.users.model import User
        
        # Converte para dict se for objeto do Model
        data = bancada.to_dict() if hasattr(bancada, "to_dict") else dict(bancada)
        
        # Popula Categoria
        category = await Category.find({"id": bancada.category_id}).first()
        data["category"] = category
        
        # Popula Owner
        owner = await User.find({"id": bancada.owner_id}).first()
        data["owner"] = owner
        
        return data

    @staticmethod
    async def get_bench_by_id(bancada_id: str, user_id: Optional[str] = None) -> dict:
        """
        Retorna detalhes de uma bancada enriquecida com categoria, owner e a role do usuário.
        """
        bancada = await Bancada.find({"id": bancada_id}).first()
        if not bancada:
            return {}

        # Popula dados básicos
        data = await BancadaService.enrich_bancada(bancada)

        role = None
        if user_id:
            member = await BancadaMember.find({
                "bancada_id": bancada_id,
                "user_id": user_id
            }).first()
            if member:
                role = member.role

        return {
            "bancada": data,
            "role": role
        }


    @staticmethod
    async def add_delivery_person(bancada_id: str, user_id: str) -> BancadaDeliveryPerson:
        """Envia um convite para um utilizador ser entregador de uma bancada."""
        from modules.notifications.service import notification_service
        
        # Verifica se já existe vínculo ou convite
        existing = await BancadaDeliveryPerson.find({
            "bancada_id": bancada_id,
            "user_id": user_id
        }).first()
        
        if existing:
            if existing.status == "ACCEPTED":
                return existing # Já é entregador
            # Se estava rejeitado ou inativo, reinicia como PENDING
            existing.status = "PENDING"
            existing.is_active = True
            await existing.save()
            invitation = existing
        else:
            invitation = BancadaDeliveryPerson(
                bancada_id=bancada_id, 
                user_id=user_id,
                status="PENDING"
            )
            await invitation.save()
            
        # Envia notificação
        bancada = await BancadaService.get_by_id(bancada_id)
        await notification_service.create_notification({
            "user_id": user_id,
            "titulo": "Convite de Entrega",
            "descricao": f"A bancada {bancada.name} convidou você para ser entregador oficial.",
            "type": "COURIER_INVITE",
            "payload": {
                "bancada_id": bancada_id,
                "invitation_id": str(invitation.id)
            }
        })
            
        return invitation

    @staticmethod
    async def remove_delivery_person(bancada_id: str, user_id: str) -> bool:
        """Remove o vínculo de um entregador com a bancada."""
        from .model import BancadaDeliveryPerson
        dp = await BancadaDeliveryPerson.find({
            "bancada_id": bancada_id,
            "user_id": user_id
        }).first()
        
        if dp:
            dp.is_active = False
            await dp.save()
            return True
        return False

    @staticmethod
    async def list_delivery_people(bancada_id: str) -> List[dict]:
        """Lista todos os entregadores ativos de uma bancada."""
        from .model import BancadaDeliveryPerson
        from modules.users.model import User
        
        links = await BancadaDeliveryPerson.find({"bancada_id": bancada_id, "is_active": True}).all()
        
        result = []
        for link in links:
            user = await User.find({"id": link.user_id}).first()
            if user:
                result.append({
                    "id": link.id,
                    "user": user,
                    "created_at": link.created_at
                })
        return result

bancada_service = BancadaService()

