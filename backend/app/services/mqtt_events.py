"""MQTT 事件監聽:外部設備(如 ESP32)發布事件觸發設備控制。

Topic 約定(prefix 預設 homekit):
- 訂閱 {prefix}/events/{device_id}:payload 為控制指令 JSON,如 {"power": true}

指令經 capability 驗證後由對應協議的 adapter 送出,與前端 REST 控制走同一條
路徑,因此目標設備不限協議(mqtt / xiaomi-miio 皆可)。
broker 斷線時自動重連;單一事件處理失敗只記 log,不中斷監聽。
"""
import logging

import aiomqtt
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import get_settings
from app.mqtt_listener import ResilientMqttListener, parse_device_id, parse_json_object
from app.services.device_service import DeviceService

logger = logging.getLogger(__name__)


class MqttEventListener:
    def __init__(
        self,
        device_service: DeviceService,
        session_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        prefix = get_settings().mqtt_topic_prefix
        self._device_service = device_service
        self._session_factory = session_factory
        self._listener = ResilientMqttListener(
            f"{prefix}/events/+",
            self._handle_message,
            log_name="MQTT 事件監聽",
        )

    @property
    def is_running(self) -> bool:
        return self._listener.is_running

    async def start(self) -> None:
        await self._listener.start()

    async def stop(self) -> None:
        await self._listener.stop()

    async def _handle_message(self, message: aiomqtt.Message) -> None:
        device_id = parse_device_id(message.topic, index=-1)
        if device_id is None:
            return

        params = parse_json_object(
            message.payload, context=f"事件訊息 (device {device_id})"
        )
        if params is None:
            return

        try:
            async with self._session_factory() as session:
                await self._device_service.send_command(session, device_id, params)
            logger.info("事件觸發成功 device=%s params=%s", device_id, params)
        except Exception:  # noqa: BLE001  單一事件失敗不可中斷監聽
            logger.exception("事件觸發失敗 device=%s params=%s", device_id, params)
