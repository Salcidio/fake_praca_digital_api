from fastapi import WebSocket
from typing import Dict, List
import json

class ConnectionManager:
    def __init__(self):
        # Mapeia chat_id para uma lista de WebSockets
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, chat_id: str):
        await websocket.accept()
        if chat_id not in self.active_connections:
            self.active_connections[chat_id] = []
        self.active_connections[chat_id].append(websocket)

    def disconnect(self, websocket: WebSocket, chat_id: str):
        if chat_id in self.active_connections:
            if websocket in self.active_connections[chat_id]:
                self.active_connections[chat_id].remove(websocket)
            if len(self.active_connections[chat_id]) == 0:
                del self.active_connections[chat_id]

    async def broadcast_to_chat(self, chat_id: str, message: dict):
        if chat_id in self.active_connections:
            for connection in self.active_connections[chat_id]:
                try:
                    # Enviar o JSON dumps porque Pydantic dicts costumam precisar de serialização
                    await connection.send_text(json.dumps(message, default=str))
                except Exception as e:
                    print(f"Error sending message to socket: {e}")
                    # Pode desconectar em caso de erro

manager = ConnectionManager()
