from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from loguru import logger

from app.services.voice.voice_bot import create_voice_bot

router = APIRouter()


@router.websocket("/ws")
async def voice_websocket(websocket: WebSocket):
    """WebSocket endpoint for Pipecat voice mode."""
    await websocket.accept()
    try:
        await create_voice_bot(websocket)
    except WebSocketDisconnect:
        logger.info("Voice WebSocket disconnected")
    except Exception as exc:
        logger.exception(f"Voice WebSocket error: {exc}")
        try:
            await websocket.close(code=1011, reason=str(exc))
        except Exception:
            pass
