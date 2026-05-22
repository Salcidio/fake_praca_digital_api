from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Query, BackgroundTasks
from typing import List, Optional
from .service import product_service
from .evaluation_service import evaluation_service
from .schema import (
    ProductCreate, ProductResponse, ProductUpdate,
    ShareProductRequest, PaginatedProductResponse,
    ProductEvaluationCreate, ProductEvaluationResponse, AffiliateMetricsResponse,
)
from api.v1.deps import get_current_user_id, get_current_user_id_optional
from modules.bancadas.service import bancada_service
from core.storage import storage_service
from core.watermark import add_watermark_to_image, add_watermark_to_video
import os
import uuid

router = APIRouter()

@router.post("/{product_id}/media", response_model=ProductResponse)
async def upload_product_media(
    product_id: str,
    files: List[UploadFile] = File(...),
    _ = Depends(get_current_user_id)
):
    product = await product_service.get_by_id(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    logo_path = os.path.join("assets", "logo_praca.png")
    new_urls = []

    for file in files:
        filename = f"products/{product_id}/{uuid.uuid4()}_{file.filename}"
        
        # Processar e Enviar
        content = await file.read()
        try:
            if file.content_type.startswith("video") or file.content_type.startswith("audio"):
                content = await add_watermark_to_video(content, logo_path)
            elif file.content_type.startswith("image") or file.content_type in ["image/heic", "image/heif"]:
                content = add_watermark_to_image(content, logo_path)
        except Exception as e:
            print(f"Erro ao processar mídia para {file.filename}: {e}")
        
        url = await storage_service.upload_file(content, filename, file.content_type)
        
        if url:
            new_urls.append(url)
    
    if not new_urls:
        raise HTTPException(status_code=500, detail="Failed to upload any file")
    
    # Update product media list
    media = getattr(product, "media", [])
    media.extend(new_urls)
    product.media = media
    await product.save()
    
    return product

@router.post("/", response_model=ProductResponse)
async def create_product(product_req: ProductCreate, _ = Depends(get_current_user_id)):
    # TODO: Validar se o usuário tem permissão na bancada
    return await product_service.create_product(product_req.dict())

@router.get("/", response_model=PaginatedProductResponse)
async def list_all_products(
    category_id: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100)
):
    filters = {}
    if category_id:
        filters["categoria_produto_id"] = category_id
    
    result = await product_service.list_all(filters, page, size)
    
    return {
        "items": result["items"],
        "pagination": {
            "total": result["total"],
            "page": result["page"],
            "size": result["size"],
            "has_more": result["has_more"]
        }
    }

@router.get("/bancada/{bancada_id}", response_model=List[ProductResponse])
async def list_products_by_bancada(bancada_id: str,background_tasks:BackgroundTasks):
    return await product_service.list_by_bancada(bancada_id)

@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: str,
    background_tasks: BackgroundTasks,
    current_user_id: Optional[str] = Depends(get_current_user_id_optional)
):
    product = await product_service.get_by_id(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    try:
        from integrations.olap.service import OLAPService
        bancada_id = str(product.bancada_id.id if hasattr(product.bancada_id, "id") else product.bancada_id)
        # Track product view
        background_tasks.add_task(
            OLAPService.track_bench_product_view,
            str(product.id),
            bancada_id,
            current_user_id or "anonymous"
        )
        # Track product reached
        background_tasks.add_task(
            OLAPService.track_product_user_reached,
            str(product.id),
            current_user_id or "anonymous",
            bancada_id
        )
        
    except Exception as e:
        print(f"[OLAP]  Falha ao agendar eventos OLAP do produto: {e}")

    return product

@router.get("/verifyBancadaProductMember/{product_id}")
async def verify_bancada_product_member(
    product_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Verifica se o usuário tem autoridade para editar o produto (é OWNER ou ADMIN da bancada).
    """
    product = await product_service.get_by_id(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Pega o ID da bancada (que já vem populada no service.get_by_id se houver)
    bancada_id = str(product.bancada_id.id if hasattr(product.bancada_id, "id") else product.bancada_id)
    
    role = await bancada_service.get_user_role(bancada_id, current_user_id)
    return {"status": role in ["OWNER", "ADMIN"]}

@router.patch("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: str, 
    product_update: ProductUpdate,
    _ = Depends(get_current_user_id)
):
    product = await product_service.update_product(product_id, product_update.dict(exclude_none=True))
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product

@router.delete("/{product_id}")
async def delete_product(product_id: str, _ = Depends(get_current_user_id)):
    success = await product_service.delete_product(product_id)
    if not success:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"status": "success"}

@router.post("/share", response_model=ProductResponse, response_model_exclude_none=True, status_code=201)
async def share_product(
    data: ShareProductRequest,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Repartilha (afilia) um produto para o catálogo de outra bancada.

    - **bancada_id**: ID da bancada de destino (onde o produto vai aparecer)
    - **produto_id**: ID do produto original a partilhar

    Apenas OWNER ou ADMIN da bancada de destino podem repartilhar.
    O produto deve ter percentagem_afiliacao > 0.
    """
    # Verifica se o utilizador tem permissão na bancada de destino
    role = await bancada_service.get_user_role(data.bancada_id, current_user_id)
    if role not in ["OWNER", "ADMIN"]:
        raise HTTPException(
            status_code=403,
            detail="Apenas OWNER ou ADMIN da bancada podem repartilhar produtos."
        )

    # Obtém o member_id do utilizador na bancada de destino
    from modules.bancadas.model import BancadaMember
    member = await BancadaMember.find({
        "bancada_id": data.bancada_id,
        "user_id": current_user_id
    }).first()
    if not member:
        raise HTTPException(status_code=403, detail="Membro não encontrado na bancada.")

    return await product_service.share_product(
        produto_id=data.produto_id,
        target_bancada_id=data.bancada_id,
        target_member_id=str(member.id)
    )

@router.get("/{product_id}/affiliates", response_model=List[ProductResponse])
async def list_product_affiliates(product_id: str):
    """Retorna a lista de bancadas que estão a promover este produto."""
    return await product_service.list_affiliates(product_id)


# ═══════════════════════════════════════════════════
# AVALIAÇÕES DE PRODUTOS
# ═══════════════════════════════════════════════════

@router.get(
    "/{product_id}/avaliations",
    response_model=List[ProductEvaluationResponse],
    summary="Listar avaliações do produto",
    tags=["product-evaluations"],
)
async def list_evaluations(product_id: str):
    """
    Retorna todas as avaliações (comentários + estrelas) de um produto,
    com os dados do utilizador populados.
    """
    return await evaluation_service.list_evaluations(product_id)


@router.post(
    "/{product_id}/avaliations",
    response_model=ProductEvaluationResponse,
    status_code=201,
    summary="Avaliar produto",
    tags=["product-evaluations"],
)
async def create_evaluation(
    product_id: str,
    data: ProductEvaluationCreate,
    background_tasks: BackgroundTasks,
    current_user_id: str = Depends(get_current_user_id),
):
    """
    Cria uma avaliação (1-5 estrelas) para um produto. Apenas **1 avaliação por utilizador** é permitida.
    O `rating_avg` e `rating_count` do produto são atualizados automaticamente.
    """
    return await evaluation_service.create_evaluation(
        product_id, current_user_id, data.stars, data.comment, background_tasks=background_tasks
    )


@router.post(
    "/{product_id}/avaliations/{evaluation_id}/reply",
    response_model=ProductEvaluationResponse,
    summary="Responder a avaliação",
    tags=["product-evaluations"],
)
async def reply_evaluation(
    product_id: str,
    evaluation_id: str,
    reply: str,
    current_user_id: str = Depends(get_current_user_id),
):
    """
    Permite à bancada dona do produto responder publicamente a uma avaliação.
    Apenas OWNER ou ADMIN da bancada podem responder.
    """
    # Determina a bancada do produto
    product = await product_service.get_by_id(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Produto não encontrado.")

    bancada_id = str(product.bancada_id.id if hasattr(product.bancada_id, "id") else product.bancada_id)
    role = await bancada_service.get_user_role(bancada_id, current_user_id)
    if role not in ["OWNER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Apenas OWNER ou ADMIN podem responder avaliações.")

    return await evaluation_service.reply_evaluation(evaluation_id, bancada_id, reply)


# ═══════════════════════════════════════════════════
# MÉTRICAS DE AFILIAÇÃO
# ═══════════════════════════════════════════════════

@router.get(
    "/{product_id}/affiliate/metrics",
    response_model=AffiliateMetricsResponse,
    summary="Métricas de afiliação do produto",
    tags=["affiliates"],
)
async def get_affiliate_metrics(
    product_id: str,
    current_user_id: str = Depends(get_current_user_id),
):
    """
    Retorna as métricas de desempenho do produto afiliado na bancada do utilizador autenticado.

    - **total_sales**: número de vendas do produto afiliado
    - **total_commission**: valor total ganho em comissões (AOA)
    - **total_views**: visualizações registadas (score)
    """
    # Determina a bancada do utilizador
    from modules.bancadas.model import BancadaMember
    member = await BancadaMember.find({"user_id": current_user_id}).first()
    if not member:
        raise HTTPException(status_code=404, detail="Utilizador não pertence a nenhuma bancada.")

    bancada_id = str(member.bancada_id.id if hasattr(member.bancada_id, "id") else member.bancada_id)
    return await evaluation_service.get_affiliate_metrics(product_id, bancada_id)
