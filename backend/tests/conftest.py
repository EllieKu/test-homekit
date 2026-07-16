"""測試共用 fixtures 與 helpers:測試資料庫、FakeAdapter、ASGI client、測試替身。"""
import asyncio
import os
import sys
import tempfile
from types import SimpleNamespace
from typing import Any

# 必須在 import app 模組前設定,database.py 於 import 時建立 engine
_TEST_DB = os.path.join(tempfile.mkdtemp(prefix="homekit-test-"), "test.db")
os.environ["HOMEKIT_DATABASE_URL"] = f"sqlite+aiosqlite:///{_TEST_DB}"

# aiomqtt(底層 paho-mqtt)需要 SelectorEventLoop 的 add_reader/add_writer,
# Windows 預設是 ProactorEventLoop,見 run.py 同樣的處理。
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import pytest
from httpx import ASGITransport, AsyncClient

from app.adapters.base import BaseAdapter
from app.adapters.registry import _REGISTRY, register
from app.database import Base, engine
from app.main import create_app
from app.models.device import Device


class FakeAdapter(BaseAdapter):
    """測試用 adapter:記錄收到的操作並立即回報狀態。"""

    protocol = "fake"
    instances: list["FakeAdapter"] = []

    def __init__(self, on_state) -> None:
        super().__init__(on_state)
        self.devices: dict[str, Device] = {}
        self.commands: list[tuple[str, dict[str, Any]]] = []
        self.started = False
        FakeAdapter.instances.append(self)

    async def start(self) -> None:
        self.started = True

    async def stop(self) -> None:
        self.started = False

    async def add_device(self, device: Device) -> None:
        self.devices[device.id] = device
        await self._on_state(device.id, {"power": False}, True)

    async def remove_device(self, device_id: str) -> None:
        self.devices.pop(device_id, None)

    async def send_command(self, device: Device, params: dict[str, Any]) -> None:
        self.commands.append((device.id, params))
        await self._on_state(device.id, params, True)


if "fake" not in _REGISTRY:
    register(FakeAdapter)


class StateRecorder:
    """記錄 adapter 上報的 (device_id, state, online),作為 on_state callback。"""

    def __init__(self) -> None:
        self.updates: list[tuple[str, dict[str, Any], bool]] = []

    async def __call__(self, device_id: str, state: dict[str, Any], online: bool):
        self.updates.append((device_id, state, online))


def message(topic: str, payload: bytes) -> SimpleNamespace:
    """模擬 aiomqtt.Message(handler 只用到 topic 與 payload)。"""
    return SimpleNamespace(topic=topic, payload=payload)


def make_device(
    device_id: str = "1",
    *,
    name: str = "測試",
    type: str = "fan",
    protocol: str = "fake",
    config: dict[str, Any] | None = None,
) -> Device:
    device = Device(name=name, type=type, protocol=protocol, connection_config=config or {})
    device.id = device_id
    return device


@pytest.fixture(autouse=True)
async def clean_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    FakeAdapter.instances.clear()
    yield
    await engine.dispose()


@pytest.fixture
async def client():
    app = create_app()
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            ac.app = app  # 讓測試可以取用 app.state
            yield ac


def fake_adapter() -> FakeAdapter:
    assert FakeAdapter.instances, "尚未有任何 FakeAdapter 被建立"
    return FakeAdapter.instances[-1]
