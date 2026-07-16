"""Adapter 註冊表:protocol 字串 -> adapter class。

新增品牌:新增 app/adapters/<brand>.py,實作 BaseAdapter 並加上 @register
裝飾器即可,啟動時會自動掃描載入;其餘 CRUD、控制、狀態推送流程完全不用改。
"""
import asyncio
import logging
import pkgutil
from importlib import import_module
from typing import Any

from app.adapters.base import AdapterError, BaseAdapter, StateCallback
from app.models.device import Device

logger = logging.getLogger(__name__)

_REGISTRY: dict[str, type[BaseAdapter]] = {}


def register(cls: type[BaseAdapter]) -> type[BaseAdapter]:
    if not cls.protocol:
        raise ValueError(f"{cls.__name__} 必須定義 protocol 名稱")
    if cls.protocol in _REGISTRY:
        raise ValueError(f"protocol 重複註冊: {cls.protocol}")
    _REGISTRY[cls.protocol] = cls
    return cls


def available_protocols() -> list[str]:
    return sorted(_REGISTRY)


def get_adapter_class(protocol: str) -> type[BaseAdapter]:
    cls = _REGISTRY.get(protocol)
    if cls is None:
        raise AdapterError(f"未知的協議: {protocol},支援: {available_protocols()}")
    return cls


def load_builtin_adapters() -> None:
    """import app/adapters 下所有模組,讓各模組的 @register 生效。"""
    import app.adapters as adapters_pkg

    for module_info in pkgutil.iter_modules(adapters_pkg.__path__):
        import_module(f"app.adapters.{module_info.name}")


class AdapterManager:
    """持有各協議 adapter 實例,並把設備操作分派給正確的 adapter。"""

    def __init__(self, on_state: StateCallback) -> None:
        self._on_state = on_state
        self._adapters: dict[str, BaseAdapter] = {}
        self._lock = asyncio.Lock()

    async def _get_or_start(self, protocol: str) -> BaseAdapter:
        async with self._lock:
            adapter = self._adapters.get(protocol)
            if adapter is None:
                adapter = get_adapter_class(protocol)(self._on_state)
                await adapter.start()
                self._adapters[protocol] = adapter
            return adapter

    async def add_device(self, device: Device) -> None:
        adapter = await self._get_or_start(device.protocol)
        await adapter.add_device(device)

    async def remove_device(self, device: Device) -> None:
        adapter = self._adapters.get(device.protocol)
        if adapter is not None:
            await adapter.remove_device(device.id)

    async def send_command(self, device: Device, params: dict[str, Any]) -> None:
        adapter = await self._get_or_start(device.protocol)
        await adapter.send_command(device, params)

    async def stop_all(self) -> None:
        for protocol, adapter in list(self._adapters.items()):
            try:
                await adapter.stop()
            except Exception:  # noqa: BLE001
                logger.exception("關閉 adapter 失敗: %s", protocol)
        self._adapters.clear()
