from PIL import Image
import io

def process_image(file_content: bytes, max_size_mb: int = 10, quality: int = 80) -> bytes:
    """
    Valida tamanho, redimensiona e comprime a imagem.
    Retorna os bytes da imagem processada (em JPEG).
    """
    # 1. Validação de tamanho inicial
    if len(file_content) > max_size_mb * 1024 * 1024:
        raise ValueError(f"O arquivo excede o limite de {max_size_mb}MB.")

    try:
        # Abrir imagem
        image = Image.open(io.BytesIO(file_content))
        
        # Converter para RGB (remove transparência se houver, necessário para JPEG)
        if image.mode in ('RGBA', 'P'):
            image = image.convert('RGB')

        # 2. Redimensionamento Inteligente (Max 1920px width/height)
        max_dimension = 1920
        if max(image.size) > max_dimension:
            image.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)

        # 3. Compressão
        output = io.BytesIO()
        image.save(output, format='JPEG', quality=quality, optimize=True)
        return output.getvalue()

    except Exception as e:
        raise ValueError(f"Erro ao processar imagem: {str(e)}")
