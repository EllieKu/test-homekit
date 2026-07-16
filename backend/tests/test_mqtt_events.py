"""MQTT 事件監聽(ESP32 觸發設備控制)的單元測試(不需 broker)。"""
from typing import Any

import pytest

from app.services.device_service import DeviceNotFoundError
from app.services.mqtt_events import MqttEventListener
from tests.conftest import message


class FakeDeviceService:
    def __init__(self) -> None:
        self.commands: list[tuple[str, dict[str, Any]]] = []
        self.error: Exception | None = None

    async def send_command(self, session, device_id: str, params: dict) -> dict:
        if self.error is not None:
            raise self.error
        self.commands.append((device_id, params))
        return params


class FakeSessionFactory:
    """最小的 async context manager,取代 async_sessionmaker。"""

    def __call__(self):
        return self

    async def __aenter__(self):
        return None

    async def __aexit__(self, *args):
        return False


@pytest.fixture
def service() -> FakeDeviceService:
    return FakeDeviceService()


@pytest.fixture
def listener(service: FakeDeviceService) -> MqttEventListener:
    return MqttEventListener(service, FakeSessionFactory())


async def test_event_triggers_device_command(listener, service):
    await listener._handle_message(message("homekit/events/3", b'{"power": true}'))

    assert service.commands == [("3", {"power": True})]


@pytest.mark.parametrize(
    "topic,payload",
    [
        ("homekit/events/3", b"not json"),
        ("homekit/events/3", b"[1, 2]"),
        ("homekit/events/3", b'"on"'),
    ],
)
async def test_malformed_events_are_ignored(listener, service, topic, payload):
    await listener._handle_message(message(topic, payload))

    assert service.commands == []


async def test_command_failure_does_not_raise(listener, service):
    service.error = DeviceNotFoundError("找不到設備 id=99")

    await listener._handle_message(message("homekit/events/99", b'{"power": true}'))

    assert service.commands == []


async def test_lifespan_starts_event_listener(client):
    event_listener = client.app.state.event_listener

    assert isinstance(event_listener, MqttEventListener)
    assert event_listener.is_running
