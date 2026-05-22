import os
from b2sdk.v2 import B2Api, InMemoryAccountInfo
from core.config import settings
from typing import Optional

class StorageService:
    def __init__(self):
        self.key_id = settings.B2_KEY_ID
        self.application_key = settings.B2_APPLICATION_KEY
        self.bucket_name = settings.B2_BUCKET_NAME
        self.api = None
        self.bucket = None
        
        if all([self.key_id, self.application_key, self.bucket_name]):
            try:
                info = InMemoryAccountInfo()
                self.api = B2Api(info)
                self.api.authorize_account("production", self.key_id, self.application_key)
                self.bucket = self.api.get_bucket_by_name(self.bucket_name)
                print(f"Backblaze B2 conectado com sucesso ao bucket: {self.bucket_name}")
            except Exception as e:
                print(f"Erro ao conectar ao Backblaze B2: {str(e)}")

    async def upload_file(self, file_content: bytes, filename: str, content_type: str) -> Optional[str]:
        """
        Upload de arquivo para o Backblaze B2 a partir de bytes.
        Retorna a URL pública do arquivo.
        """
        if not self.bucket:
            raise Exception("BACKBLAZE B2 NÃO CONFIGURADO. Verifique as credenciais no arquivo .env ou core/config.py.")

        try:
            file_info = self.bucket.upload_bytes(
                file_content,
                filename,
                content_type=content_type
            )
            # Constrói a URL pública (Friendly URL)
            base_url = settings.B2_ENDPOINT.rstrip("/")
            url = f"{base_url}/file/{self.bucket_name}/{filename}"
            return url
        except Exception as e:
            print(f"Erro no upload para B2: {str(e)}")
            return None

    async def upload_fileobj(self, fileobj, filename: str, content_type: str) -> Optional[str]:
        """
        Upload de arquivo para o Backblaze B2 a partir de um objeto de arquivo (ex: UploadFile.file).
        Usa um arquivo temporário para garantir compatibilidade com b2sdk.
        """
        if not self.bucket:
            raise Exception("BACKBLAZE B2 NÃO CONFIGURADO.")

        import tempfile
        import shutil

        temp_path = None
        try:
            # Cria um arquivo temporário físico para o b2sdk processar "bem"
            with tempfile.NamedTemporaryFile(delete=False) as tmp:
                shutil.copyfileobj(fileobj, tmp)
                temp_path = tmp.name

            # O upload_local_file do b2sdk é o mais robusto (suporta grandes arquivos e threads)
            file_info = self.bucket.upload_local_file(
                local_file=temp_path,
                file_name=filename,
                content_type=content_type
            )
            
            base_url = settings.B2_ENDPOINT.rstrip("/")
            url = f"{base_url}/file/{self.bucket_name}/{filename}"
            return url
        except Exception as e:
            print(f"Erro no upload_fileobj para B2: {str(e)}")
            return None
        finally:
            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)

    async def delete_file(self, filename: str):
        """
        Remove um arquivo do Backblaze B2.
        """
        if not self.bucket:
            return

        try:
            # Para deletar no B2, normalmente precisamos do file_id ou buscar pelo nome
            # Simplificado: buscar o arquivo pelo nome no bucket
            file_versions = self.bucket.list_file_names(filename, 1)
            for version, _ in file_versions:
                if version.file_name == filename:
                    self.api.delete_file_version(version.id_, version.file_name)
                    break
        except Exception as e:
            print(f"Erro ao deletar arquivo no B2: {str(e)}")

storage_service = StorageService()
