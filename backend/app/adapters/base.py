"""協議 Adapter 抽象層。

每個品牌/協議實作一個 BaseAdapter 子類,設備狀態一律透過 on_state callback
上報給 StateManager,控制指令透過 send_command() 下達。
"""
from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable
from typing import Any

from app.models.device import Device

# (device_id, state, online) -> None
StateCallback = Callable[[str, dict[str, Any], bool], Awaitable[None]]


class AdapterError(RuntimeError):
    """Adapter 操作失敗(連線中斷、設備無回應等)。"""


class BaseAdapter(ABC):
    """單一協議的接入層;一個 protocol 對應一個 adapter 實例,管理該協議下所有設備。"""

    protocol: str = ""

    def __init__(self, on_state: StateCallback) -> None:
        self._on_state = on_state

    @abstractmethod
    async def start(self) -> None:
        """啟動 adapter(建立連線、開始監聽)。不可因外部服務未就緒而拋出例外。"""

    @abstractmethod
    async def stop(self) -> None:
        """關閉連線並釋放資源。"""

    @abstractmethod
    async def add_device(self, device: Device) -> None:
        """開始追蹤一台設備(訂閱 topic / 啟動輪詢)。"""

    @abstractmethod
    async def remove_device(self, device_id: str) -> None:
        """停止追蹤一台設備。"""

    @abstractmethod
    async def send_command(self, device: Device, params: dict[str, Any]) -> None:
        """下達已通過 capability 驗證的控制指令。"""
