from __future__ import annotations

import asyncio
import json
from typing import AsyncIterator, Dict, Any

import websockets


async def stream_events(local_api_port: int) -> AsyncIterator[Dict[str, Any]]:
    uri = f"ws://127.0.0.1:{local_api_port}/api/ws"
    async with websockets.connect(uri) as websocket:
        async for message in websocket:
            try:
                yield json.loads(message)
            except json.JSONDecodeError:
                continue

