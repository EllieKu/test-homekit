"""小米 MIoT adapter。

connection_config 需求:{"ip": "192.168.x.x", "token": "32碼token"}
MIoT 沒有主動推送,以固定週期輪詢 get_properties 取得狀態。

python-miio 是同步函式庫,所有呼叫皆以 asyncio.to_thread 包裝避免阻塞 event loop。
讀寫皆走 MIoT 協定(get_properties / set_properties),capability 參數以
(siid, piid) 對照 MIoT 屬性;預設對照表以實測機種為準(dmaker.fan.p30、
yeelink.light.mono6),型號差異可透過 connection_config 的 "prop_map" 覆寫
(值為 [siid, piid]),不需改程式碼。

注意:僅支援 MIoT 世代設備;約 2018 年前只支援舊式 miIO get_prop 的機種無法使用。
"""
import asyncio
import logging
from typing import Any

import miio

from app.adapters.base import AdapterError, BaseAdapter, StateCallback
from app.adapters.registry import register
from app.config import get_settings
from app.models.device import Device

logger = logging.getLogger(__name__)


# capability 參數 -> (siid, piid),同一份對照供讀取與寫入使用
DEFAULT_PROP_MAPS: dict[str, dict[str, tuple[int, int]]] = {
    "fan": {"power": (2, 1), "speed": (2, 2), "oscillate": (2, 4)},
    "light": {"power": (2, 1), "brightness": (2, 3)},
}

MIOT_OK = 0  # get/set_properties 回傳項目的成功 code


@register
class XiaomiMiioAdapter(BaseAdapter):
    protocol = "xiaomi-miio"

    def __init__(self, on_state: StateCallback) -> None:
        super().__init__(on_state)
        self._poll_interval = get_settings().miio_poll_interval
        # device_id -> (輪詢 task, miio.Device)
        self._poll_tasks: dict[str, asyncio.Task[None]] = {}
        self._miio_devices: dict[str, Any] = {}
        # 指令後補抓狀態的背景 task;保留參照避免被 GC,結束即移除
        self._refresh_tasks: set[asyncio.Task[None]] = set()

    async def start(self) -> None:
        pass  # 無全域連線;每台設備於 add_device 時各自建立

    async def stop(self) -> None:
        tasks = [*self._poll_tasks.values(), *self._refresh_tasks]
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        self._poll_tasks.clear()
        self._refresh_tasks.clear()
        self._miio_devices.clear()

    async def add_device(self, device: Device) -> None:
        config = device.connection_config or {}
        ip, token = config.get("ip"), config.get("token")
        if not ip or not token:
            logger.error("小米設備 %s 缺少 ip/token 設定", device.id)
            await self._on_state(device.id, {}, False)
            return
        self._miio_devices[device.id] = miio.Device(ip, token)
        self._poll_tasks[device.id] = asyncio.create_task(self._poll_loop(device))

    async def remove_device(self, device_id: str) -> None:
        task = self._poll_tasks.pop(device_id, None)
        if task is not None:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        self._miio_devices.pop(device_id, None)

    async def send_command(self, device: Device, params: dict[str, Any]) -> None:
        miio_device = self._miio_devices.get(device.id)
        if miio_device is None:
            raise AdapterError(f"小米設備 {device.id} 未連線(檢查 python-miio 與 ip/token)")

        prop_map = _merged_prop_map(device)
        payload = []
        for key, value in params.items():
            entry = prop_map.get(key)
            if entry is None:
                raise AdapterError(f"小米 {device.type} 沒有 {key} 的屬性對照,請於 prop_map 設定")
            siid, piid = entry
            payload.append({"did": key, "siid": siid, "piid": piid, "value": value})

        try:
            results = await asyncio.to_thread(miio_device.send, "set_properties", payload)
        except Exception as exc:  # miio 例外類型繁雜,統一轉為 AdapterError
            raise AdapterError(f"小米設備指令失敗: {exc}") from exc
        failed = [r.get("did") for r in results if r.get("code", MIOT_OK) != MIOT_OK]
        if failed:
            raise AdapterError(f"小米設備拒絕指令參數: {', '.join(map(str, failed))}")

        # 指令送出後在背景補抓一次狀態(經 WS 推送),不拖慢 HTTP 回應
        refresh = asyncio.create_task(self._poll_once(device))
        self._refresh_tasks.add(refresh)
        refresh.add_done_callback(self._refresh_tasks.discard)

    async def _poll_loop(self, device: Device) -> None:
        while True:
            try:
                await self._poll_once(device)
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001
                logger.exception("小米設備 %s 輪詢異常", device.id)
                await self._on_state(device.id, {}, False)
            await asyncio.sleep(self._poll_interval)

    async def _poll_once(self, device: Device) -> None:
        miio_device = self._miio_devices.get(device.id)
        if miio_device is None:
            return
        prop_map = _merged_prop_map(device)
        if not prop_map:
            return
        request = [
            {"did": key, "siid": siid, "piid": piid} for key, (siid, piid) in prop_map.items()
        ]
        try:
            results = await asyncio.to_thread(miio_device.send, "get_properties", request)
        except Exception as exc:  # noqa: BLE001
            logger.warning("小米設備 %s 讀取狀態失敗: %s", device.id, exc)
            await self._on_state(device.id, {}, False)
            return
        # 個別屬性 code != 0(型號不支援該屬性)不影響其他屬性,略過即可
        state = {r["did"]: r.get("value") for r in results if r.get("code", MIOT_OK) == MIOT_OK}
        await self._on_state(device.id, state, True)


def _merged_prop_map(device: Device) -> dict[str, tuple[int, int]]:
    """預設對照表 + connection_config["prop_map"] 覆寫(JSON 陣列轉 tuple)。"""
    overrides = (device.connection_config or {}).get("prop_map", {})
    return {
        **DEFAULT_PROP_MAPS.get(device.type, {}),
        **{key: (entry[0], entry[1]) for key, entry in overrides.items()},
    }
