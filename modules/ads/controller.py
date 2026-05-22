from fastapi import APIRouter, Depends, HTTPException, status, File, UploadFile
from typing import Optional
from datetime import datetime

from .schema import AdCreate, AdUpdate, AdResponse, AdListResponse
from .service import ad_service
from api.v1.deps import get_current_user_id
from modules.bancadas.service import bancada_service
from core.storage import storage_service
from core.image_utils import process_image

router = APIRouter()


# ---------------------------------------------------------------------------
# Helper – enforce bancada ownership/admin
# ---------------------------------------------------------------------------

async def _require_bancada_role(bancada_id: str, user_id: str) -> None:
    role = await bancada_service.get_user_role(bancada_id, user_id)
    if role not in ["OWNER", "ADMIN"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Apenas OWNER ou ADMIN da bancada podem gerir anúncios.",
        )


# ---------------------------------------------------------------------------
# POST /  — Create ad
# ---------------------------------------------------------------------------

@router.post(
    "/",
    response_model=AdResponse,
    status_code=status.HTTP_201_CREATED,
    response_model_exclude_none=True,
)
async def create_ad(
    data: AdCreate,
    current_user_id: str = Depends(get_current_user_id),
):
    """
    Cria um novo anúncio vinculado a uma bancada.
    Apenas OWNER ou ADMIN da bancada podem criar anúncios.
    """
    await _require_bancada_role(data.bancada_id, current_user_id)

    payload = data.dict()
    # Serialize nested discount model → plain dict
    if payload.get("discount") and not isinstance(payload["discount"], dict):
        payload["discount"] = payload["discount"]
    return await ad_service.create_ad(payload)


# ---------------------------------------------------------------------------
# GET /  — List all ads (optional filter by bancada_id)
# ---------------------------------------------------------------------------

@router.get("/", response_model=AdListResponse)
async def list_ads(
    bancada_id: Optional[str] = None,
    is_active: Optional[bool] = None,
    skip: int = 0,
    limit: int = 50,
):
    """
    Lista anúncios. Filtra opcionalmente por bancada_id e/ou is_active.
    Suporta paginação via skip e limit.
    """
    filters: dict = {}
    if bancada_id:
        filters["bancada_id"] = bancada_id
    if is_active is not None:
        filters["is_active"] = is_active

    items, total = await ad_service.list_ads(filters, skip, limit)
    return {
        "items": items,
        "total": total,
        "skip": skip,
        "limit": limit,
        "has_more": (skip + limit) < total,
    }


# ---------------------------------------------------------------------------
# GET /{ad_id}  — Get ad detail
# ---------------------------------------------------------------------------

@router.get("/{ad_id}", response_model=AdResponse, response_model_exclude_none=True)
async def get_ad(ad_id: str):
    """
    Retorna os detalhes de um anúncio pelo seu ID.
    """
    ad = await ad_service.get_by_id(ad_id)
    if not ad:
        raise HTTPException(status_code=404, detail="Anúncio não encontrado.")
    return ad


# ---------------------------------------------------------------------------
# PATCH /{ad_id}  — Update ad
# ---------------------------------------------------------------------------

@router.patch("/{ad_id}", response_model=AdResponse, response_model_exclude_none=True)
async def update_ad(
    ad_id: str,
    data: AdUpdate,
    current_user_id: str = Depends(get_current_user_id),
):
    """
    Actualiza os dados de um anúncio.
    Apenas OWNER ou ADMIN da bancada podem realizar esta acção.
    """
    ad = await ad_service.get_by_id(ad_id)
    if not ad:
        raise HTTPException(status_code=404, detail="Anúncio não encontrado.")

    await _require_bancada_role(ad.bancada_id, current_user_id)

    payload = data.dict(exclude_unset=True)
    # Flatten nested DiscountInfo if present
    if "discount" in payload and payload["discount"] is not None:
        payload["discount"] = payload["discount"] if isinstance(payload["discount"], dict) else payload["discount"].dict()

    updated = await ad_service.update_ad(ad_id, payload)
    if not updated:
        raise HTTPException(status_code=500, detail="Erro ao actualizar anúncio.")
    return updated


# ---------------------------------------------------------------------------
# DELETE /{ad_id}  — Delete ad
# ---------------------------------------------------------------------------

@router.delete("/{ad_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_ad(
    ad_id: str,
    current_user_id: str = Depends(get_current_user_id),
):
    """
    Remove um anúncio permanentemente.
    Apenas OWNER ou ADMIN da bancada podem realizar esta acção.
    """
    ad = await ad_service.get_by_id(ad_id)
    if not ad:
        raise HTTPException(status_code=404, detail="Anúncio não encontrado.")

    await _require_bancada_role(ad.bancada_id, current_user_id)

    success = await ad_service.delete_ad(ad_id)
    if not success:
        raise HTTPException(status_code=500, detail="Erro ao remover anúncio.")


# ---------------------------------------------------------------------------
# POST /{ad_id}/background-image  — Upload background image
# (mirrors bancada logo/cover pattern from bancadas/controller.py)
# ---------------------------------------------------------------------------

@router.post(
    "/{ad_id}/background-image",
    response_model=AdResponse,
    response_model_exclude_none=True,
)
async def upload_background_image(
    ad_id: str,
    file: UploadFile = File(...),
    current_user_id: str = Depends(get_current_user_id),
):
    """
    Upload da imagem de fundo do anúncio (Max 10 MB, optimizado para JPEG).
    Apenas OWNER ou ADMIN da bancada podem realizar esta acção.
    """
    ad = await ad_service.get_by_id(ad_id)
    if not ad:
        raise HTTPException(status_code=404, detail="Anúncio não encontrado.")

    await _require_bancada_role(ad.bancada_id, current_user_id)

    try:
        content = await file.read()
        optimized_content = process_image(content)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    filename = f"ad_{ad_id}_bg_{int(datetime.now().timestamp())}.jpg"
    url = await storage_service.upload_file(optimized_content, filename, "image/jpeg")

    if not url:
        raise HTTPException(status_code=500, detail="Erro ao fazer upload da imagem.")

    return await ad_service.update_ad(ad_id, {"background_image": url})
