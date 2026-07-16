"""Adapter 註冊表與 AdapterManager 的單元測試。"""
import pytest

from app.adapters.base import AdapterError, BaseAdapter
from app.adapters.registry import (
    AdapterManager,
    available_protocols,
    get_adapter_class,
    register,
)
from tests.conftest import FakeAdapter, make_device


async def noop_state(device_id, state, online):
    pass


class TestRegistry:
    def test_fake_adapter_is_registered(self):
        assert get_adapter_class("fake") is FakeAdapter
        assert "fake" in available_protocols()

    def test_unknown_protocol_raises(self):
        with pytest.raises(AdapterError, match="未知的協議"):
            get_adapter_class("zigbee")

    def test_duplicate_registration_raises(self):
        class Duplicate(FakeAdapter):
            protocol = "fake"

        with pytest.raises(ValueError, match="重複註冊"):
            register(Duplicate)

    def test_adapter_without_protocol_name_raises(self):
        class Nameless(BaseAdapter):
            protocol = ""

            async def start(self): ...
            async def stop(self): ...
            async def add_device(self, device): ...
            async def remove_device(self, device_id): ...
            async def send_command(self, device, params): ...

        with pytest.raises(ValueError, match="必須定義 protocol"):
            register(Nameless)


class TestAdapterManager:
    async def test_adapter_starts_lazily_on_first_device(self):
        manager = AdapterManager(on_state=noop_state)
        assert FakeAdapter.instances == []

        await manager.add_device(make_device())

        adapter = FakeAdapter.instances[-1]
        assert adapter.started
        assert "1" in adapter.devices

    async def test_same_protocol_reuses_adapter_instance(self):
        manager = AdapterManager(on_state=noop_state)

        await manager.add_device(make_device("1"))
        await manager.add_device(make_device("2"))

        assert len(FakeAdapter.instances) == 1

    async def test_send_command_dispatches_to_adapter(self):
        manager = AdapterManager(on_state=noop_state)
        device = make_device()
        await manager.add_device(device)

        await manager.send_command(device, {"power": True})

        assert FakeAdapter.instances[-1].commands == [("1", {"power": True})]

    async def test_stop_all_stops_adapters(self):
        manager = AdapterManager(on_state=noop_state)
        await manager.add_device(make_device())
        adapter = FakeAdapter.instances[-1]

        await manager.stop_all()

        assert not adapter.started
