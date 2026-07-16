"""設備狀態快取 + WebSocket 廣播。

Adapter 透過 update_state() 上報狀態(單向匯流),StateManager 更新快取後
即時廣播給所有 WebSocket 連線。
"""
import asyncio
import json
import logging
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class StateManager:
    def __init__(self) -> None:
        self._states: dict[str, dict[str, Any]] = {}
        self._online: dict[str, bool] = {}
        self._connections: set[WebSocket] = set()

    def get_state(self, device_id: str) -> dict[str, Any]:
        return dict(self._states.get(device_id, {}))

    def is_online(self, device_id: str) -> bool:
        return self._online.get(device_id, False)

    async def update_state(
        self, device_id: str, state: dict[str, Any], online: bool
    ) -> None:
        """Adapter 的狀態上報入口(StateCallback)。"""
        merged = {**self._states.get(device_id, {}), **state}
        if (
            merged == self._states.get(device_id)
            and online == self._online.get(device_id)
        ):
            return  # 狀態沒變就不廣播,避免洗版
        self._states[device_id] = merged
        self._online[device_id] = online
        await self._broadcast(
            {"device_id": device_id, "state": merged, "online": online}
        )

    async def remove_device(self, device_id: str) -> None:
        self._states.pop(device_id, None)
        self._online.pop(device_id, None)
        await self._broadcast({"device_id": device_id, "deleted": True})

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.add(websocket)
        # 新連線先收到所有已知狀態的快照
        for device_id, state in self._states.items():
            await websocket.send_text(
                json.dumps(
                    {
                        "device_id": device_id,
                        "state": state,
                        "online": self._online.get(device_id, False),
                    }
                )
            )

    async def disconnect(self, websocket: WebSocket) -> None:
        self._connections.discard(websocket)

    async def _broadcast(self, message: dict[str, Any]) -> None:
        if not self._connections:
            return
        connections = list(self._connections)
        payload = json.dumps(message)  # 只序列化一次,所有連線共用
        # 平行送出,避免單一慢速連線拖住 adapter 的狀態上報
        results = await asyncio.gather(
            *(ws.send_text(payload) for ws in connections), return_exceptions=True
        )
        dead = [
            ws
            for ws, result in zip(connections, results)
            if isinstance(result, BaseException)  # 連線已死,移除即可
        ]
        if dead:
            self._connections.difference_update(dead)
