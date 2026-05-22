from .model import ProductEvaluation, Product
from typing import List, Optional
from datetime import datetime
from fastapi import HTTPException, BackgroundTasks


class EvaluationService:

    @staticmethod
    async def create_evaluation(product_id: str, user_id: str, stars: int, comment: Optional[str], background_tasks: Optional[BackgroundTasks] = None) -> ProductEvaluation:
        """Cria uma avaliação de produto. Máximo 1 por utilizador por produto."""
        if stars < 1 or stars > 5:
            raise HTTPException(status_code=400, detail="A avaliação deve ser entre 1 e 5 estrelas.")

        existing = await ProductEvaluation.find({"product_id": product_id, "user_id": user_id}).first()
        if existing:
            raise HTTPException(status_code=400, detail="Já avaliou este produto.")

        evaluation = ProductEvaluation(
            product_id=product_id,
            user_id=user_id,
            stars=stars,
            comment=comment or "",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        await evaluation.save()

        # Recalcula média e contador no produto
        await EvaluationService._update_product_rating(product_id)
        # Notificar o dono da bancada e agendar eventos OLAP
        try:
            from modules.notifications.service import notification_service
            from modules.bancadas.service import bancada_service
            from modules.users.model import User
            from integrations.olap.service import OLAPService
            
            product = await Product.find({"id": product_id}).populate("bancada_id").first()
            user = await User.find({"id": user_id}).first()
            
            if product and user:
                bancada = product.bancada_id
                # Se for string, popula
                if isinstance(bancada, str):
                    bancada = await bancada_service.get_by_id(bancada)
                
                if bancada:
                    bancada_id_str = str(bancada.id)
                    if background_tasks:
                        background_tasks.add_task(OLAPService.track_bench_rating, str(evaluation.id), bancada_id_str, user_id, stars)
                        background_tasks.add_task(OLAPService.track_product_statistics_stars, user_id, product_id, bancada_id_str)
                        background_tasks.add_task(OLAPService.track_product_statistics_ratings, str(evaluation.id), product_id, user_id)
                        if comment:
                            background_tasks.add_task(OLAPService.track_bench_comment, str(evaluation.id), user_id, product_id)

                    await notification_service.create_notification({
                        "user_id": bancada.owner_id,
                        "titulo": "⭐ Nova Avaliação!",
                        "descricao": f"{user.full_name} avaliou o produto '{product.nome}' com {stars} estrelas.",
                        "type": "product_evaluation",
                        "payload": {"product_id": product_id, "stars": stars, "bancada_name": bancada.name}
                    })
        except Exception as e:
            print(f"[EVALUATION]  Falha na notificação/OLAP de avaliação: {e}")

        return evaluation


    @staticmethod
    async def list_evaluations(product_id: str) -> List[ProductEvaluation]:
        """Lista todas as avaliações de um produto com o usuário populado."""
        return await ProductEvaluation.find({"product_id": product_id}).populate("user_id").all()

    @staticmethod
    async def reply_evaluation(evaluation_id: str, bancada_id: str, reply: str) -> ProductEvaluation:
        """Permite à bancada responder a uma avaliação do seu produto."""
        evaluation = await ProductEvaluation.find({"id": evaluation_id}).populate("product_id").first()
        if not evaluation:
            raise HTTPException(status_code=404, detail="Avaliação não encontrada.")

        # Verifica que o produto pertence à bancada
        product = evaluation.product_id
        product_bancada_id = str(product.bancada_id.id if hasattr(product.bancada_id, "id") else product.bancada_id)
        if product_bancada_id != bancada_id:
            raise HTTPException(status_code=403, detail="Não tem permissão para responder a esta avaliação.")

        evaluation.reply = reply
        evaluation.replied_at = datetime.utcnow()
        await evaluation.save()

        # Notificar o utilizador sobre a resposta
        try:
            from modules.notifications.service import notification_service
            from modules.bancadas.service import bancada_service
            bancada = await bancada_service.get_by_id(bancada_id)
            
            await notification_service.create_notification({
                "user_id": evaluation.user_id,
                "titulo": "Respondeu à sua Avaliação",
                "descricao": f"A bancada '{bancada.name}' respondeu à sua avaliação do produto '{product.nome}'.",
                "type": "evaluation_reply",
                "payload": {"product_id": str(product.id), "bancada_name": bancada.name}
            })
        except Exception as e:
            print(f"[EVALUATION]  Falha na notificação de resposta: {e}")

        return evaluation

    @staticmethod
    async def get_affiliate_metrics(product_id: str, bancada_id: str) -> dict:
        """Retorna métricas de afiliação para um produto específico de uma bancada."""
        from modules.orders.model import Order, OrderItem

        # Busca o produto afiliado desta bancada
        affiliated = await Product.find({"parent_id": product_id, "bancada_id": bancada_id}).first()
        if not affiliated:
            raise HTTPException(status_code=404, detail="Produto afiliado não encontrado nesta bancada.")

        affiliated_product_id = str(affiliated.id)

        # Busca itens de pedidos concluídos deste produto afiliado
        try:
            items = await OrderItem.find({"product_id": affiliated_product_id}).all()
        except Exception:
            items = []

        total_sales = len(items)
        total_revenue = sum(getattr(i, "preco", 0) * getattr(i, "quantidade", 1) for i in items)
        commission_rate = affiliated.percentagem_afiliacao / 100
        total_commission = total_revenue * commission_rate

        return {
            "total_sales": total_sales,
            "total_commission": round(total_commission, 2),
            "total_views": affiliated.score or 0,
        }

    @staticmethod
    async def _update_product_rating(product_id: str):
        """Recalcula e atualiza rating_avg e rating_count no produto."""
        evaluations = await ProductEvaluation.find({"product_id": product_id}).all()
        count = len(evaluations)
        avg = round(sum(e.stars for e in evaluations) / count, 2) if count > 0 else 0.0

        product = await Product.find({"id": product_id}).first()
        if product:
            product.rating_avg = avg
            product.rating_count = count
            await product.save()


evaluation_service = EvaluationService()
