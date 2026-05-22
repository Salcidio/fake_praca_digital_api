from PIL import Image
import os
import io

def add_watermark_to_image(image_bytes: bytes, watermark_path: str, position: str = "top-right", padding: int = 25) -> bytes:
    """
    Adiciona uma marca d'água em uma imagem.
    """
    try:
        from pillow_heif import register_heif_opener
        register_heif_opener()
    except ImportError:
        pass

    try:
        base_image = Image.open(io.BytesIO(image_bytes))
        # Se for HEIC ou tiver canal Alpha, garantimos conversão correta
        if base_image.mode != "RGBA":
            base_image = base_image.convert("RGBA")
    except Exception as e:
        print(f"Erro ao abrir imagem (possível HEIC não suportado): {e}")
        return image_bytes

    if not os.path.exists(watermark_path):
        print(f"Marca d'água não encontrada: {watermark_path}")
        return image_bytes

    watermark = Image.open(watermark_path).convert("RGBA")
    
    # Redimensiona a marca d'água proporcionalmente (ex: 20% da largura da imagem base)
    base_w, base_h = base_image.size
    wm_w, wm_h = watermark.size
    
    scale = (base_w * 0.20) / wm_w
    new_wm_w = int(wm_w * scale)
    new_wm_h = int(wm_h * scale)
    watermark = watermark.resize((new_wm_w, new_wm_h), Image.Resampling.LANCZOS)
    
    # Define a posição
    if position == "bottom-right":
        x = base_w - new_wm_w - padding
        y = base_h - new_wm_h - padding
    elif position == "top-right":
        x = base_w - new_wm_w - padding
        y = padding
    elif position == "bottom-left":
        x = padding
        y = base_h - new_wm_h - padding
    else: # top-left
        x = padding
        y = padding
        
    # Sobrepõe a marca d'água
    base_image.paste(watermark, (x, y), watermark)
    
    # Retorna os bytes otimizados
    output = io.BytesIO()
    
    # Se a imagem base não tinha transparência (ou se queremos economizar muito espaço)
    # Convertemos para RGB e salvamos como JPEG
    if base_image.mode in ("RGBA", "P"):
        rgb_image = base_image.convert("RGB")
        rgb_image.save(output, format="JPEG", quality=85, optimize=True, progressive=True)
    else:
        base_image.save(output, format="JPEG", quality=85, optimize=True, progressive=True)
        
    return output.getvalue()

async def add_watermark_to_video(video_bytes: bytes, watermark_path: str) -> bytes:
    """
    Adiciona marca d'água em vídeo usando moviepy.
    """
    import tempfile
    import os
    from moviepy import VideoFileClip, ImageClip, CompositeVideoClip, AudioFileClip, ColorClip
    import moviepy.video.fx as vfx

    temp_video_input = None
    temp_video_output = None
    is_audio_only = False
    
    try:
        # 1. Determinar se é áudio puro (ex: WAV) ou vídeo
        # Usamos uma extensão temporária baseada no input se possível, ou tentamos detecção
        with tempfile.NamedTemporaryFile(delete=False, suffix=".tmp") as tmp_detect:
            tmp_detect.write(video_bytes)
            temp_detect_path = tmp_detect.name

        try:
            # Tenta carregar como vídeo primeiro
            clip = VideoFileClip(temp_detect_path)
        except Exception:
            # Se falhar, tenta como áudio (WAV, MP3)
            try:
                audio_clip = AudioFileClip(temp_detect_path)
                # Cria um fundo preto com a mesma duração do áudio
                # Stories costumam ter aspecto 9:16 (ex: 1080x1920)
                bg_clip = ColorClip(size=(1080, 1920), color=(0,0,0), duration=audio_clip.duration)
                clip = bg_clip.with_audio(audio_clip)
                is_audio_only = True
            except Exception as ae:
                print(f"Erro: Arquivo não é vídeo nem áudio suportado: {ae}")
                if os.path.exists(temp_detect_path): os.remove(temp_detect_path)
                return video_bytes
        
        temp_video_input = temp_detect_path

        # 2. Se houver marca d'água, processar
        if watermark_path and os.path.exists(watermark_path):
            # Carrega a logo
            wm_height = clip.h * 0.10 if clip.h > 0 else 100
            watermark = (ImageClip(watermark_path)
                        .with_duration(clip.duration)
                        .resized(height=wm_height)
                        .with_effects([vfx.Margin(right=20, top=20, opacity=0)])
                        .with_position(("right", "top")))
            
            # Sobrepõe a logo
            final_clip = CompositeVideoClip([clip, watermark])
        else:
            final_clip = clip

        # 3. Exportar para MP4 (libx264 + aac)
        temp_video_output = temp_video_input + "_out.mp4"
        final_clip.write_videofile(
            temp_video_output,
            codec="libx264",
            audio_codec="aac",
            temp_audiofile="temp-audio.m4a",
            remove_temp=True,
            logger=None,
            fps=24 if is_audio_only else None,
            preset="ultrafast", # MÁXIMA VELOCIDADE
            threads=4,          # MULTI-THREADING
            bitrate="2500k"      # LIMITA BITRATE PARA MOBILE (RÁPIDO DOWNLOAD)
        )

        # 4. Ler o resultado
        with open(temp_video_output, "rb") as f:
            processed_bytes = f.read()
            
        return processed_bytes

    except Exception as e:
        print(f"Erro ao processar mídia com MoviePy: {e}")
        return video_bytes
    finally:
        # Cleanup
        try:
            if temp_video_input and os.path.exists(temp_video_input):
                os.remove(temp_video_input)
            if temp_video_output and os.path.exists(temp_video_output):
                os.remove(temp_video_output)
        except:
            pass
