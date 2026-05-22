from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from typing import Optional, List, Any

from .service import story_service
from .schema import StoryCreate, StoryResponse, GroupedStoriesResponse
from api.v1.deps import get_current_user_id, get_current_user_id_optional
from core.storage import storage_service
import uuid
from core.watermark import add_watermark_to_image, add_watermark_to_video
import os

router = APIRouter()

@router.post("/", response_model=StoryResponse)
async def create_story(story_req: StoryCreate, _ = Depends(get_current_user_id)):
    return await story_service.create_story(story_req.dict())

@router.get("/global", response_model=List[GroupedStoriesResponse])
async def get_global_stories(user_id: Optional[str] = Depends(get_current_user_id_optional)):
    """
    Rota global que retorna todos os stories da plataforma agrupados por bancada.
    """
    grouped_stories = await story_service.list_all_active_grouped()
    # Para cada grupo, resolver 'has_starred' dos stories
    for group in grouped_stories:
        for s in group["Bancada"]["stories"]:
            s.has_starred = (user_id in s.stars) if getattr(s, "stars", None) else False
    return grouped_stories

@router.post("/{story_id}/upload", response_model=StoryResponse)
async def upload_story_media(
    story_id: str,
    file: UploadFile = File(...),
    _ = Depends(get_current_user_id)
):
    story = await story_service.get_by_id(story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")
    
    # Garante que o bancada_id seja string para o caminho
    b_id = story.bancada_id.id if hasattr(story.bancada_id, "id") else story.bancada_id
    filename = f"stories/{b_id}/{uuid.uuid4()}_{file.filename}"
    
    # Processar e Enviar
    logo_path = os.path.join("assets", "logo_praca.png")
    content = await file.read()
    
    try:
        if file.content_type.startswith("audio"):
            content = await add_watermark_to_video(content, logo_path)
        elif file.content_type.startswith("image") or file.content_type in ["image/heic", "image/heif"]:
            content = add_watermark_to_image(content, logo_path)
    except Exception as e:
        print(f"Erro ao processar mídia no story: {e}")
    
    url = await storage_service.upload_file(content, filename, file.content_type)
    
    if not url:
        raise HTTPException(status_code=500, detail="Failed to upload file")
    
    story.media_url = url
    await story.save()
    
    # Retorna populado
    return await story_service.get_by_id(story.id)

@router.get("/bancada/{bancada_id}", response_model=List[StoryResponse])
async def list_active_stories(bancada_id: str, user_id: Optional[str] = Depends(get_current_user_id_optional)):
    stories = await story_service.list_active_by_bancada(bancada_id)
    # TODO Resolver bool de 'has_starred'
    for s in stories:
        s.has_starred = (user_id in s.stars) if getattr(s, "stars", None) else False
    return stories

@router.get("/bancada/{bancada_id}/all", response_model=List[StoryResponse])
async def list_all_stories(bancada_id: str, user_id: Optional[str] = Depends(get_current_user_id_optional)):
    stories = await story_service.list_all_by_bancada(bancada_id)
    # Resolver bool de 'has_starred'
    for s in stories:
        s.has_starred = (user_id in s.stars) if getattr(s, "stars", None) else False
    return stories

@router.post("/{story_id}/view")
async def track_view(story_id: str):
    await story_service.increment_view(story_id)
    return {"status": "success"}

@router.post("/{story_id}/star")
async def toggle_star(story_id: str, user_id: str = Depends(get_current_user_id)):
    success = await story_service.toggle_star(story_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Story not found")
    # Return updated story
    updated_story = await story_service.get_by_id(story_id)
    if updated_story:
        updated_story.has_starred = (user_id in updated_story.stars) if getattr(updated_story, "stars", None) else False
    return updated_story

@router.delete("/{story_id}")
async def delete_story(story_id: str, _ = Depends(get_current_user_id)):
    success = await story_service.delete_story(story_id)
    if not success:
        raise HTTPException(status_code=404, detail="Story not found")
    return {"status": "success"}
