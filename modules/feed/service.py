from typing import List, Dict, Any, Optional
from modules.products.model import Product
from modules.stories.service import story_service
from datetime import datetime, timedelta

class FeedService:
    @staticmethod
    async def get_discovery_feed(
        page: int = 1, 
        size: int = 10, 
        category_id: str = None,
        user_id: str = None
    ) -> Dict[str, Any]:
        """
        Gera um feed de descoberta inteligente misturando produtos e stories.
        Considera: recência, pontuação global, preferências do usuário e diversidade.
        """
        # 1. Busca Preferências do Usuário (se logado)
        user_prefs = {}
        if user_id:
            from modules.users.service import user_service
            prefs = await user_service.get_preferences(user_id)
            user_prefs = {str(p.categoria_id.id if hasattr(p.categoria_id, "id") else p.categoria_id): p.peso for p in prefs}

        now = datetime.utcnow()

        # 2. Busca Stories Agrupados
        grouped_stories = await story_service.list_all_active_grouped()
        feed_items = []
        
        for group in grouped_stories:
            bancada = group["Bancada"]
            # Um story group é filtrado pela categoria da BANCADA
            b_cat_id = str(bancada.get("category_id", ""))
            if category_id and b_cat_id != category_id:
                continue

            # Calcula score base
            max_score = 0
            latest_created = now - timedelta(days=30)
            for s in bancada.get("stories", []):
                s_score = getattr(s, "score", 0)
                if s_score > max_score: max_score = s_score
                s_created = getattr(s, "created_at", latest_created)
                if s_created > latest_created: latest_created = s_created
            
            # Smart Boosting
            # Recência: Stories nas últimas 24h ganham boost
            freshness_boost = 1.0
            hours_age = (now - latest_created).total_seconds() / 3600
            if hours_age < 24: freshness_boost = 1.5
            elif hours_age < 72: freshness_boost = 1.2
            
            # Preferência do Usuário
            pref_boost = 1.0 + (user_prefs.get(b_cat_id, 0) / 10.0)

            final_score = max_score * freshness_boost * pref_boost
            
            feed_items.append({
                "type": "STORY_GROUP",
                "score": final_score,
                "created_at": latest_created,
                "bancada_id": bancada["id"],
                "data": group
            })

        # 3. Busca Produtos Ativos
        from modules.products.model import ProductStatus
        from modules.products.service import product_service
        
        product_filters = {"status": ProductStatus.AVAILABLE}
        if category_id:
            product_filters["categoria_produto_id"] = category_id
            
        products = await Product.find(product_filters).all()
        await product_service._populate_bancadas(products)
        
        for p in products:
            # Smart Boosting para Produtos
            # Recência
            freshness_boost = 1.0
            hours_age = (now - p.created_at).total_seconds() / 3600
            if hours_age < 48: freshness_boost = 1.4
            
            # Preferência do Usuário (Baseado na categoria do PRODUTO)
            # Nota: O UserPreferences atual usa categoria_id (bancada). 
            # Como bancada e produto podem ter categorias diferentes, aqui é um fallback conceitual
            # ou assume-se que se o user gosta da categoria da BANCADA dona do produto, ele gosta do produto.
            b_cat_id = str(p.bancada_id.category_id.id if hasattr(p.bancada_id.category_id, "id") else p.bancada_id.category_id)
            pref_boost = 1.0 + (user_prefs.get(b_cat_id, 0) / 10.0)
            
            final_p_score = getattr(p, "score", 0) * freshness_boost * pref_boost

            feed_items.append({
                "type": "PRODUCT",
                "score": final_p_score,
                "created_at": p.created_at,
                "bancada_id": str(p.bancada_id.id if hasattr(p.bancada_id, "id") else p.bancada_id),
                "data": p
            })

        # 4. Ordenação e Diversidade (Anti-repetição de Bancada)
        import random
        # Ordenação inicial por score + pequeno fator aleatório
        feed_items.sort(key=lambda x: (x["score"], random.random()), reverse=True)

        # Lógica de Diversidade: Se a mesma bancada aparecer muito junta, 'empurramos' para baixo
        final_feed = []
        bancada_counts = {}
        
        for item in feed_items:
            b_id = item["bancada_id"]
            count = bancada_counts.get(b_id, 0)
            
            # Se já vimos esta bancada 2 vezes nesta página/feed, penalizamos o score para a próxima inserção
            if count >= 1:
                item["score"] *= 0.7  # Penalização de 30%
            
            bancada_counts[b_id] = count + 1
            final_feed.append(item)
            
        # Re-ordena após penalização de diversidade (opcional, para ser mais agressivo)
        final_feed.sort(key=lambda x: x["score"], reverse=True)

        # 5. Paginação
        start = (page - 1) * size
        end = start + size
        paginated_items = final_feed[start:end]
        
        total = len(final_feed)
        has_more = end < total

        return {
            "items": paginated_items,
            "pagination": {
                "total": total,
                "page": page,
                "size": size,
                "has_more": has_more
            }
        }

    @staticmethod
    async def get_mobile_feed(
        page: int = 1,
        size: int = 20,
        category_id: str = None,
        user_id: str = None,
    ) -> Dict[str, Any]:
        """
        Mobile feed: interleaves Products and Ads in strict alternation.
        Pattern per page slot: PRODUCT → AD → PRODUCT → AD → …
        Ads pool is cycled when exhausted. Both pools are shuffled on every
        request so the user never sees the same sequence twice.
        """
        import random
        from modules.products.model import Product, ProductStatus
        from modules.products.service import product_service
        from modules.ads.model import Ad

        # 1. Products pool -----------------------------------------------
        product_filters: Dict[str, Any] = {"status": ProductStatus.AVAILABLE}
        if category_id:
            product_filters["categoria_produto_id"] = category_id

        products = await Product.find(product_filters).all()
        await product_service._populate_bancadas(products)

        # 2. Ads pool ----------------------------------------------------
        ads = await Ad.find({"is_active": True}).all()

        # 3. Shuffle both pools independently for dynamic feel -----------
        random.shuffle(products)
        random.shuffle(ads)

        # 4. Interleave: P0, A0, P1, A1, P2, A2 … (ads cycle) -----------
        interleaved = []
        for i, product in enumerate(products):
            interleaved.append({"type": "PRODUCT", "data": product})
            if ads:
                interleaved.append({"type": "AD", "data": ads[i % len(ads)]})

        # 5. Paginate ----------------------------------------------------
        total = len(interleaved)
        start = (page - 1) * size
        end = start + size

        return {
            "items": interleaved[start:end],
            "pagination": {
                "total": total,
                "page": page,
                "size": size,
                "has_more": end < total,
            },
        }


feed_service = FeedService()
