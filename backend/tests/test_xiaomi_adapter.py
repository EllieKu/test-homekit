"""小米 MIoT adapter 的單元測試(mock python-miio,不需實體設備)。"""
import asyncio
from types import SimpleNamespace
from typing import Any

import pytest

import app.adapters.xiaomi_miio as xiaomi_module
from app.adapters.base import AdapterError
from app.adapters.xiaomi_miio import XiaomiMiioAdapter
from app.models.device import Device
from tests.conftest import StateRecorder, make_device

# get_properties 回應用的模擬設備狀態(did -> value)
FAKE_PROP_VALUES: dict[str, Any] = {"power": True, "speed": 2, "oscillate": False}


class FakeMiioDevice:
    """模擬 miio.Device:記錄 send 呼叫並回應 MIoT get/set_properties。"""

    created: list["FakeMiioDevice"] = []

    def __init__(self, ip: str, token: str) -> None:
        self.ip, self.token = ip, token
        self.calls: list[tuple[str, list[Any]]] = []
        # did -> code,測試可改寫以模擬個別屬性失敗
        self.result_codes: dict[str, int] = {}
        FakeMiioDevice.created.append(self)

    def send(self, method: str, args: list[Any]) -> Any:
        self.calls.append((method, args))
        if method == "get_properties":
            return [
                {**req, "code": self.result_codes.get(req["did"], 0),
                 "value": FAKE_PROP_VALUES.get(req["did"])}
                for req in args
            ]
        if method == "set_properties":
            return [
                {"did": req["did"], "code": self.result_codes.get(req["did"], 0)}
                for req in args
            ]
        return ["ok"]


def make_fan(device_id: str = "1", config: dict | None = None) -> Device:
    return make_device(
        device_id,
        name="米家電扇",
        protocol="xiaomi-miio",
        config={"ip": "192.168.1.20", "token": "a" * 32} if config is None else config,
    )


@pytest.fixture(autouse=True)
def fake_miio(monkeypatch):
    FakeMiioDevice.created.clear()
    monkeypatch.setattr(xiaomi_module, "miio", SimpleNamespace(Device=FakeMiioDevice))


@pytest.fixture
async def adapter():
    recorder = StateRecorder()
    adapter = XiaomiMiioAdapter(on_state=recorder)
    adapter.recorder = recorder  # type: ignore[attr-defined]
    await adapter.start()
    yield adapter
    await adapter.stop()


async def test_add_device_starts_polling_and_reports_state(adapter):
    await adapter.add_device(make_fan())
    await asyncio.sleep(0.05)  # 讓輪詢 task 跑第一輪

    method, request = FakeMiioDevice.created[0].calls[0]
    assert method == "get_properties"
    assert {"did": "power", "siid": 2, "piid": 1} in request
    device_id, state, online = adapter.recorder.updates[-1]
    assert device_id == "1"
    assert online is True
    assert state == {"power": True, "speed": 2, "oscillate": False}


async def test_add_device_without_token_marks_offline(adapter):
    await adapter.add_device(make_fan(config={"ip": "192.168.1.20"}))

    assert adapter.recorder.updates == [("1", {}, False)]
    assert FakeMiioDevice.created == []


async def test_send_command_maps_params_to_set_properties(adapter):
    device = make_fan()
    await adapter.add_device(device)

    await adapter.send_command(device, {"power": True, "speed": 3})

    set_calls = [args for method, args in FakeMiioDevice.created[0].calls
                 if method == "set_properties"]
    assert len(set_calls) == 1
    payload = set_calls[0]
    assert {"did": "power", "siid": 2, "piid": 1, "value": True} in payload
    assert {"did": "speed", "siid": 2, "piid": 2, "value": 3} in payload


async def test_send_command_to_unknown_device_raises(adapter):
    with pytest.raises(AdapterError, match="未連線"):
        await adapter.send_command(make_fan(device_id="99"), {"power": True})


async def test_send_command_rejected_by_device_raises(adapter):
    device = make_fan()
    await adapter.add_device(device)
    FakeMiioDevice.created[0].result_codes["speed"] = -4003

    with pytest.raises(AdapterError, match="speed"):
        await adapter.send_command(device, {"speed": 3})


async def test_prop_map_override_from_connection_config(adapter):
    device = make_fan()
    device.connection_config = {
        "ip": "192.168.1.20",
        "token": "a" * 32,
        # JSON 設定用陣列表示 (siid, piid)
        "prop_map": {"power": [3, 7]},
    }
    await adapter.add_device(device)

    await adapter.send_command(device, {"power": False})

    set_calls = [args for method, args in FakeMiioDevice.created[0].calls
                 if method == "set_properties"]
    assert {"did": "power", "siid": 3, "piid": 7, "value": False} in set_calls[0]


async def test_poll_skips_unsupported_props(adapter):
    device = make_fan()
    await adapter.add_device(device)
    FakeMiioDevice.created[0].result_codes["oscillate"] = -4004
    await asyncio.sleep(0)

    await adapter._poll_once(device)

    _, state, online = adapter.recorder.updates[-1]
    assert online is True
    assert "oscillate" not in state
    assert state["power"] is True


async def test_remove_device_stops_polling(adapter):
    device = make_fan()
    await adapter.add_device(device)

    await adapter.remove_device(device.id)

    assert adapter._poll_tasks == {}
    assert adapter._miio_devices == {}
