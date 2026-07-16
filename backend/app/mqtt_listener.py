"""共用的 MQTT 監聽機制:連線、訂閱、斷線重連,與 payload 解析 helpers。

MqttAdapter(狀態上報)與 MqttEventListener(事件觸發)共用同一套
「有韌性的訂閱迴圈」,各自只提供 topic pattern 與訊息處理邏輯。
"""
import asyncio
import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any

import aiomqtt

from app.config import get_settings

logger = logging.getLogger(__name__)

MessageHandler = Callable[[aiomqtt.Message], Awaitable[None]]
ConnectedHook = Callable[[aiomqtt.Client], Awaitable[None]]
DisconnectedHook = Callable[[], Awaitable[None]]


class ResilientMqttListener:
    """訂閱單一 topic pattern 並把訊息交給 handler;斷線後自動重連。

    broker 位置與重連間隔一律取自 settings;stop() 以取消 task 收尾,
    不會阻擋應用程式啟動或關閉。
    """

    def __init__(
        self,
        topic: str,
        handler: MessageHandler,
        *,
        log_name: str = "MQTT",
        on_connected: ConnectedHook | None = None,
        on_disconnected: DisconnectedHook | None = None,
    ) -> None:
        settings = get_settings()
        self._host = settings.mqtt_host
        self._port = settings.mqtt_port
        self._reconnect_interval = settings.mqtt_reconnect_interval
        self._topic = topic
        self._handler = handler
        self._log_name = log_name
        self._on_connected = on_connected
        self._on_disconnected = on_disconnected
        self._task: asyncio.Task[None] | None = None

    @property
    def is_running(self) -> bool:
        return self._task is not None

    async def start(self) -> None:
        self._task = asyncio.create_task(self._listen_loop())

    async def stop(self) -> None:
        if self._task is not None:
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)
            self._task = None

    async def _listen_loop(self) -> None:
        while True:
            try:
                async with aiomqtt.Client(self._host, port=self._port) as client:
                    if self._on_connected is not None:
                        await self._on_connected(client)
                    await client.subscribe(self._topic)
                    logger.info(
                        "%s 已連線 %s:%s", self._log_name, self._host, self._port
                    )
                    async for message in client.messages:
                        await self._handler(message)
            except asyncio.CancelledError:
                raise
            except aiomqtt.MqttError as exc:
                if self._on_disconnected is not None:
                    await self._on_disconnected()
                logger.warning(
                    "%s 連線中斷(%s),%.0f 秒後重連",
                    self._log_name,
                    exc,
                    self._reconnect_interval,
                )
                await asyncio.sleep(self._reconnect_interval)


def parse_device_id(topic: Any, *, index: int) -> str | None:
    """從 topic 以 / 分段後的第 index 段(可為負值)取出 device_id(UUID 字串)。

    分段不存在或為空字串時記 log 並回傳 None。
    """
    try:
        segment = str(topic).split("/")[index]
    except IndexError:
        logger.warning("忽略無法解析的 topic: %s", topic)
        return None
    if not segment:
        logger.warning("忽略無法解析的 topic: %s", topic)
        return None
    return segment


def parse_json_object(payload: Any, *, context: str) -> dict[str, Any] | None:
    """把 MQTT payload 解析為 JSON 物件;非 JSON 或非物件時記 log 並回傳 None。"""
    if isinstance(payload, (bytes, bytearray)):
        payload = payload.decode("utf-8", errors="replace")
    try:
        data = json.loads(str(payload))
    except json.JSONDecodeError:
        logger.warning("忽略非 JSON 的%s: %r", context, payload)
        return None
    if not isinstance(data, dict):
        logger.warning("忽略非物件的%s: %r", context, data)
        return None
    return data
