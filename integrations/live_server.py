import httpx
from core.config import settings
import logging

logger = logging.getLogger(__name__)

class LiveServerClient:
    def __init__(self):
        self.base_url = settings.LIVE_SERVER_URL

    async def notify_start(self, live_id: str, stream_key: str = None):
        """
        Notifica o Live Server para preparar a ingestão da live.
        Apenas necessário para lives baseadas em RTMP/OBS.
        """
        if not stream_key:
            logger.info(f"Ignorando notificação RTMP para live WebRTC: {live_id}")
            return True

        url = f"{self.base_url}/api/rtmp/start"
        payload = {
            "liveId": live_id,
            "streamKey": stream_key
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json=payload, timeout=5.0)
                if response.status_code != 200:
                    logger.error(f"Erro ao notificar Live Server: {response.text}")
                    return False
                return True
        except Exception as e:
            logger.error(f"Falha na comunicação com Live Server: {e}")
            return False

    async def notify_stop(self, live_id: str):
        """
        Notifica o Live Server para parar a ingestão e transcodificação.
        """
        url = f"{self.base_url}/api/rtmp/stop"
        payload = {"liveId": live_id}
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json=payload, timeout=5.0)
                return response.status_code == 200
        except Exception as e:
            logger.error(f"Falha ao parar live no Live Server: {e}")
            return False

    async def notify_reaction(self, live_id: str, user_id: str, reaction_type: str, total_count: int):
        """
        Notifica o Live Server sobre uma nova reação para broadcast.
        """
        url = f"{self.base_url}/api/lives/{live_id}/reaction"
        payload = {
            "liveId": live_id,
            "userId": user_id,
            "type": reaction_type,
            "total": total_count
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json=payload, timeout=3.0)
                return response.status_code == 200
        except Exception as e:
            logger.debug(f"Falha ao notificar reação ao Live Server (opcional): {e}")
            return False


live_server_client = LiveServerClient()
