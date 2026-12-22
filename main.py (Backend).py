# main.py - FastAPI backend server for AI, Voice, and Vision processing with WebSocket streaming
import asyncio
import base64
import json
import logging
import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Backend Server",
    description="Server handling AI, Voice, and Vision logic with WebSocket streaming",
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


class AIRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=10000)
    model: str = Field(default="default", description="Model identifier")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=1024, ge=1, le=4096)
    stream: bool = Field(default=False)


class VoiceRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    voice: str = Field(default="default", description="Voice profile identifier")
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    pitch: float = Field(default=1.0, ge=0.5, le=2.0)


class VisionRequest(BaseModel):
    image_base64: str = Field(..., description="Base64 encoded image data")
    task: str = Field(default="analyze", description="Vision task type")
    confidence_threshold: float = Field(default=0.5, ge=0.0, le=1.0)


class AIResponse(BaseModel):
    id: str
    content: str
    model: str
    tokens_used: int
    timestamp: str


class VoiceResponse(BaseModel):
    id: str
    audio_base64: str
    duration_ms: int
    voice: str
    timestamp: str


class VisionResponse(BaseModel):
    id: str
    detections: list[dict[str, Any]]
    description: str
    confidence: float
    timestamp: str


class ErrorResponse(BaseModel):
    id: str
    error: str
    detail: str
    timestamp: str


# --- WebSocket Connection Manager ---

class ConnectionManager:
    def __init__(self) -> None:
        self.active_connections: dict[str, WebSocket] = {}
        self.connection_services: dict[str, ServiceType] = {}

    async def connect(self, websocket: WebSocket, connection_id: str, service: ServiceType) -> None:
        await websocket.accept()
        self.active_connections[connection_id] = websocket
        self.connection_services[connection_id] = service
        logger.info(f"WebSocket connected: {connection_id} ({service.value})")

    def disconnect(self, connection_id: str) -> None:
        self.active_connections.pop(connection_id, None)
        self.connection_services.pop(connection_id, None)
        logger.info(f"WebSocket disconnected: {connection_id}")

    async def send_message(self, connection_id: str, message: dict[str, Any]) -> None:
        websocket = self.active_connections.get(connection_id)
        if websocket:
            await websocket.send_text(json.dumps(message))

    async def broadcast(self, message: dict[str, Any]) -> None:
        for connection_id in list(self.active_connections.keys()):
            await self.send_message(connection_id, message)

    def get_active_count(self) -> int:
        return len(self.active_connections)


manager = ConnectionManager()


# --- AI Processing Logic ---

async def process_ai_request(request: AIRequest) -> AIResponse:
    """Simulate AI text generation processing."""
    await asyncio.sleep(0.1)
    response_content = f"Processed AI request with model '{request.model}': {request.prompt[:100]}"
    return AIResponse(
        id=str(uuid.uuid4()),
        content=response_content,
        model=request.model,
        tokens_used=len(response_content.split()),
        timestamp=datetime.utcnow().isoformat(),
    )


async def stream_ai_response(connection_id: str, request: AIRequest) -> None:
    """Stream AI response in chunks via WebSocket."""
    chunks = [
        "This is a ",
        "streamed response ",
        "from the AI model. ",
        "Each chunk is sent ",
        "as it becomes available.",
    ]
    for i, chunk in enumerate(chunks):
        message = {
            "type": MessageType.STREAM_CHUNK.value,
            "connection_id": connection_id,
            "chunk": chunk,
            "chunk_index": i,
            "is_final": i == len(chunks) - 1,
            "timestamp": datetime.utcnow().isoformat(),
        }
        await manager.send_message(connection_id, message)
        await asyncio.sleep(0.05)


# --- Voice Processing Logic ---

async def process_voice_request(request: VoiceRequest) -> VoiceResponse:
    """Simulate voice synthesis processing."""
    await asyncio.sleep(0.2)
    # Generate placeholder audio data (simulated)
    audio_data = base64.b64encode(f"synthetic_audio_{request.text[:50]}".encode()).decode()
    duration = len(request.text) * 100  # Simulated duration
    return VoiceResponse(
        id=str(uuid.uuid4()),
        audio_base64=audio_data,
        duration_ms=duration,
        voice=request.voice,
        timestamp=datetime.utcnow().isoformat(),
    )


async def process_voice_stream(connection_id: str, request: VoiceRequest) -> None:
    """Stream voice synthesis chunks via WebSocket."""
    text_chunks = request.text.split()
    for i, chunk in enumerate(text_chunks):
        audio_chunk = base64.b64encode(f"audio_chunk_{chunk}".encode()).decode()
        message = {
            "type": MessageType.STREAM_CHUNK.value,
            "connection_id": connection_id,
            "audio_chunk": audio_chunk,
            "chunk_index": i,
            "is_final": i == len(text_chunks) - 1,
            "timestamp": datetime.utcnow().isoformat(),
        }
        await manager.send_message(connection_id, message)
        await asyncio.sleep(0.03)


# --- Vision Processing Logic ---

async def process_vision_request(request: VisionRequest) -> VisionResponse:
    """Simulate vision analysis processing."""
    await asyncio.sleep(0.3)
    try:
        image_data = base64.b64decode(request.image_base64)
        image_size = len(image_data)
    except Exception:
        image_size = 0

    detections = [
        {
            "label": "object",
            "confidence": 0.92,
            "bbox": {"x": 10, "y": 20, "width": 100, "height": 150},
        },
        {
            "label": "scene",
            "confidence": 0.87,
            "bbox": {"x": 0, "y": 0, "width": 640, "height": 480},
        },
    ]
    # Filter by confidence threshold
    detections = [d for d in detections if d["confidence"] >= request.confidence_threshold]

    return VisionResponse(
        id=str(uuid.uuid4()),
        detections=detections,
        description=f"Image analysis complete. Detected {len(detections)} objects. Image size: {image_size} bytes.",
        confidence=max((d["confidence"] for d in detections), default=0.0),
        timestamp=datetime.utcnow().isoformat(),
    )


async def process_vision_stream(connection_id: str, request: VisionRequest) -> None:
    """Stream vision analysis results via WebSocket."""
    try:
        image_data = base64.b64decode(request.image_base64)
    except Exception:
        image_data = b""

    steps = ["Analyzing image...", "Detecting objects...", "Generating description...", "Complete."]
    for i, step in enumerate(steps):
        message = {
            "type": MessageType.STREAM_CHUNK.value,
            "connection_id": connection_id,
            "status": step,
            "chunk_index": i,
            "is_final": i == len(steps) - 1,
            "timestamp": datetime.utcnow().isoformat(),
        }
        await manager.send_message(connection_id, message)
        await asyncio.sleep(0.1)


# --- REST API Endpoints ---

@app.get("/")
async def root() -> dict[str, str]:
    return {"status": "ok", "service": "AI Backend Server", "version": "1.0.0"}


@app.get("/health")
async def health_check() -> dict[str, Any]:
    return {
        "status": "healthy",
        "active_connections": manager.get_active_count(),
        "timestamp": datetime.utcnow().isoformat(),
    }


@app.post("/api/ai/generate", response_model=AIResponse)
async def ai_generate(request: AIRequest) -> AIResponse:
    if request.stream:
        raise HTTPException(
            status_code=400,
            detail="Streaming requests must use WebSocket. Connect to /ws/ai",
        )
    return await process_ai_request(request)


@app.post("/api/voice/synthesize", response_model=VoiceResponse)
async def voice_synthesize(request: VoiceRequest) -> VoiceResponse:
    return await process_voice_request(request)


@app.post("/api/vision/analyze", response_model=VisionResponse)
async def vision_analyze(request: VisionRequest) -> VisionResponse:
    return await process_vision_request(request)


@app.post("/api/vision/upload")
async def vision_upload(file: UploadFile = File(...)) -> dict[str, Any]:
    contents = await file.read()
    encoded = base64.b64encode(contents).decode()
    vision_request = VisionRequest(image_base64=encoded, task="analyze")
    result = await process_vision_request(vision_request)
    return result.model_dump()


# --- WebSocket Endpoints ---

@app.websocket("/ws/ai")
async def websocket_ai(websocket: WebSocket) -> None:
    connection_id = str(uuid.uuid4())
    await manager.connect(websocket, connection_id, ServiceType.AI)
    try:
        while True:
            data = await websocket.receive_text()
            try:
                payload = json.loads(data)
                message_type = payload.get("type", "request")

                if message_type == MessageType.PING.value:
                    await websocket.send_text(json.dumps({
                        "type": MessageType.PONG.value,
                        "timestamp": datetime.utcnow().isoformat(),
                    }))
                    continue

                request = AIRequest(**payload)
                if request.stream:
                    await stream_ai_response(connection_id, request)
                else:
                    result = await process_ai_request(request)
                    await manager.send_message(connection_id, {
                        "type": MessageType.RESPONSE.value,
                        "connection_id": connection_id,
                        "data": result.model_dump(),
                        "timestamp": datetime.utcnow().isoformat(),
                    })
            except json.JSONDecodeError:
                await manager.send_message(connection_id, {
                    "type": MessageType.ERROR.value,
                    "connection_id": connection_id,
                    "error": "Invalid JSON payload",
                    "timestamp": datetime.utcnow().isoformat(),
                })
            except Exception as e:
                await manager.send_message(connection_id, {
                    "type": MessageType.ERROR.value,
                    "connection_id": connection_id,
                    "error": str(e),
                    "timestamp": datetime.utcnow().isoformat(),
                })
    except WebSocketDisconnect:
        manager.disconnect(connection_id)


@app.websocket("/ws/voice")
async def websocket_voice(websocket: WebSocket) -> None:
    connection_id = str(uuid.uuid4())
    await manager.connect(websocket, connection_id, ServiceType.VOICE)
    try:
        while True:
            data = await websocket.receive_text()
            try:
                payload = json.loads(data)
                message_type = payload.get("type", "request")

                if message_type == MessageType.PING.value:
                    await websocket.send_text(json.dumps({
                        "type": MessageType.PONG.value,
                        "timestamp": datetime.utcnow().isoformat(),
                    }))
                    continue

                request = VoiceRequest(**payload)
                if payload.get("stream", False):
                    await process_voice_stream(connection_id, request)
                else:
                    result = await process_voice_request(request)
                    await manager.send_message(connection_id, {
                        "type": MessageType.RESPONSE.value,
                        "connection_id": connection_id,
                        "data": result.model_dump(),
                        "timestamp": datetime.utcnow().isoformat(),
                    })
            except json.JSONDecodeError:
                await manager.send_message(connection_id, {
                    "type": MessageType.ERROR.value,
                    "connection_id": connection_id,
                    "error": "Invalid JSON payload",
                    "timestamp": datetime.utcnow().isoformat(),
                })
            except Exception as e:
                await manager.send_message(connection_id, {
                    "type": MessageType.ERROR.value,
                    "connection_id": connection_id,
                    "error": str(e),
                    "timestamp": datetime.utcnow().isoformat(),
                })
    except WebSocketDisconnect:
        manager.disconnect(connection_id)


@app.websocket("/ws/vision")
async def websocket_vision(websocket: WebSocket) -> None:
    connection_id = str(uuid.uuid4())
    await manager.connect(websocket, connection_id, ServiceType.VISION)
    try:
        while True:
            data = await websocket.receive_text()
            try:
                payload = json.loads(data)
                message_type = payload.get("type", "request")

                if message_type == MessageType.PING.value:
                    await websocket.send_text(json.dumps({
                        "type": MessageType.PONG.value,
                        "timestamp": datetime.utcnow().isoformat(),
                    }))
                    continue

                request = VisionRequest(**payload)
                if payload.get("stream", False):
                    await process_vision_stream(connection_id, request)
                else:
                    result = await process_vision_request(request)
                    await manager.send_message(connection_id, {
                        "type": MessageType.RESPONSE.value,
                        "connection_id": connection_id,
                        "data": result.model_dump(),
                        "timestamp": datetime.utcnow().isoformat(),
                    })
            except json.JSONDecodeError:
                await manager.send_message(connection_id, {
                    "type": MessageType.ERROR.value,
                    "connection_id": connection_id,
                    "error": "Invalid JSON payload",
                    "timestamp": datetime.utcnow().isoformat(),
                })
            except Exception as e:
                await manager.send_message(connection_id, {
                    "type": MessageType.ERROR.value,
                    "connection_id": connection_id,
                    "error": str(e),
                    "timestamp": datetime.utcnow().isoformat(),
                })
    except WebSocketDisconnect:
        manager.disconnect(connection_id)


@app.websocket("/ws/status")
async def websocket_status(websocket: WebSocket) -> None:
    connection_id = str(uuid.uuid4())
    await manager.connect(websocket, connection_id, ServiceType.AI)
    try:
        while True:
            await asyncio.sleep(5)
            await manager.send_message(connection_id, {
                "type": "status",
                "active_connections": manager.get_active_count(),
                "timestamp": datetime.utcnow().isoformat(),
            })
    except WebSocketDisconnect:
        manager.disconnect(connection_id)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
