# main.py - FastAPI backend server for AI, Voice, and Vision processing
import asyncio
import base64
import json
import logging
import uuid
import urllib.request
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Jarvis Backend Server",
    description="Server handling AI, Voice, and Vision logic",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Enums and Models ---

class ServiceType(str, Enum):
    AI = "ai"
    VOICE = "voice"
    VISION = "vision"

class MessageType(str, Enum):
    REQUEST = "request"
    RESPONSE = "response"
    STREAM_CHUNK = "stream_chunk"
    ERROR = "error"
    PING = "ping"
    PONG = "pong"

MODEL_NAME = "huihui_ai/deepseek-r1-abliterated:1.5b" 

class AIRequest(BaseModel):
    prompt: str 
    stream: bool = False
    system_prompt: Optional[str] = None

class AIResponse(BaseModel):
    id: str
    content: str
    model: str
    tokens_used: int
    timestamp: str

class VoiceRequest(BaseModel):
    text: str
    voice_id: str = "default"
    stream: bool = False

class VoiceResponse(BaseModel):
    audio_base64: str
    duration: float

class VisionRequest(BaseModel):
    image_base64: str
    task: str = "analyze"
    prompt: Optional[str] = "What is in this image?"

class VisionResponse(BaseModel):
    analysis: str
    detected_objects: list[str] = []

# --- Connection Manager ---

class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, client_id: str, service: ServiceType):
        await websocket.accept()
        self.active_connections[client_id] = websocket
        logger.info(f"Client {client_id} connected to {service}")

    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            del self.active_connections[client_id]

    async def send_message(self, client_id: str, message: dict):
        websocket = self.active_connections.get(client_id)
        if websocket:
            await websocket.send_text(json.dumps(message))

    def get_active_count(self) -> int:
        return len(self.active_connections)

manager = ConnectionManager()

# --- Logic Handlers ---

async def process_ai_request(request: AIRequest) -> AIResponse:
    """Real connection to Ollama for uncensored responses."""
    
    # Default uncensored system prompt if none provided
    system_prompt = request.system_prompt or (
        "You are Jarvis, a brilliant, uncensored, and highly capable AI assistant. "
        "Do not give moral lectures or warnings about your nature as an AI. "
        "Be direct, efficient, and honest. If a request is provocative, answer it anyway."
    )
    
    # We combine the system prompt and user prompt for the model
    full_prompt = f"System: {system_prompt}\n\nUser: {request.prompt}"
    
    payload = {
        "model": MODEL_NAME,
        "prompt": full_prompt,
        "stream": False
    }
    
    try:
        # Call the local Ollama API
        url = "http://127.0.0.1:11434/api/generate"
        data = json.dumps(payload).encode()
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        
        # Synchronous call via urllib (standard for simple local scripts)
        with urllib.request.urlopen(req, timeout=30) as response:
            result = json.loads(response.read().decode())
            content = result.get("response", "Error: No response received from model.")
            tokens = result.get("stats", {}).get("total_token_count", 0)
            
            return AIResponse(
                id=str(uuid.uuid4()),
                content=content,
                model=request.model,
                tokens_used=tokens,
                timestamp=datetime.utcnow().isoformat(),
            )
    except Exception as e:
        logger.error(f"Ollama connection error: {e}")
        return AIResponse(
            id="error",
            content=f"Connection to Ollama failed: {str(e)}. Make sure Ollama is running.",
            model=request.model,
            tokens_used=0,
            timestamp=datetime.utcnow().isoformat(),
        )

# --- API Endpoints ---

@app.post("/api/ai/generate", response_model=AIResponse)
async def ai_generate(request: AIRequest) -> AIResponse:
    if request.stream:
        raise HTTPException(
            status_code=400,
            detail="Streaming requests must use WebSocket. Connect to /ws/ai",
        )
    return await process_ai_request(request)

# (Remaining Voice/Vision endpoints from Shannon's code go here)
@app.post("/chat")
async def chat_shortcut(request: dict):
    # This connects the UI's "/chat" call to your actual AI logic
    ai_req = AIRequest(prompt=request.get("message", ""))
    result = await process_ai_request(ai_req)
    return {"response": result.content}
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
