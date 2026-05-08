"""
WebSocket endpoint — live layoff alerts + survival updates via Redis pub/sub.
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

import redis.asyncio as aioredis
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from core.config import settings
from core.redis import get_redis

log = logging.getLogger(__name__)
router = APIRouter()

_connections: set[WebSocket] = set()


@router.websocket("/ws/live")
async def ws_live(websocket: WebSocket):
    await websocket.accept()
    _connections.add(websocket)

    pubsub = get_redis().pubsub()
    await pubsub.subscribe("alerts:global")

    try:
        await websocket.send_json({"type": "connected", "message": "Live feed active"})

        async def reader():
            async for message in pubsub.listen():
                if message["type"] == "message":
                    try:
                        data = json.loads(message["data"])
                        await websocket.send_json(data)
                    except Exception:
                        pass

        reader_task = asyncio.create_task(reader())

        while True:
            try:
                await asyncio.wait_for(websocket.receive_text(), timeout=30)
            except asyncio.TimeoutError:
                await websocket.send_json({"type": "ping"})
            except WebSocketDisconnect:
                break

        reader_task.cancel()

    except WebSocketDisconnect:
        pass
    except Exception as e:
        log.error(f"WebSocket error: {e}")
    finally:
        _connections.discard(websocket)
        await pubsub.unsubscribe("alerts:global")


async def broadcast_alert(payload: dict[str, Any]) -> None:
    r = get_redis()
    await r.publish("alerts:global", json.dumps(payload))
