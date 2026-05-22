from fastapi import APIRouter, Query, Depends
from typing import Optional
from .service import feed_service
from .schema import FeedResponse
from api.v1.deps import get_current_user_id

router = APIRouter()

@router.get("/", response_model=FeedResponse)
async def get_discovery_feed(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=50),
    category_id: Optional[str] = Query(None),
    current_user_id: Optional[str] = Depends(get_current_user_id)
):
    """
    Retorna o feed de descoberta com scroll infinito, misturando produtos e stories.
    Agora inclui lógica inteligente de personalização e variedade.
    """
    return await feed_service.get_discovery_feed(page, size, category_id, current_user_id)


@router.get("/mobile")
async def get_mobile_feed(
    page: int = Query(1, ge=1, description="Página actual (começa em 1)."),
    size: int = Query(20, ge=1, le=100, description="Número de itens por página (máx. 100)."),
    category_id: Optional[str] = Query(None, description="Filtra por categoria de produto."),
    current_user_id: Optional[str] = Depends(get_current_user_id),
):
    """
    Feed dinâmico para aplicação móvel.

    Alterna **PRODUCT → AD → PRODUCT → AD → …** de forma que cada chamada
    retorna uma sequência diferente (ambas as pools são shuffled por pedido).
    Quando o pool de anúncios é menor que o de produtos, os anúncios são
    ciclados para preencher todas as posições ímpares.

    **Resposta:** lista de `{ type: "PRODUCT" | "AD", data: {...} }`.
    """
    return await feed_service.get_mobile_feed(page, size, category_id, current_user_id)
