"""設備 CRUD 與控制的商業邏輯,串接 DB、AdapterManager 與 StateManager。"""
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.base import AdapterError
from app.adapters.registry import AdapterManager, get_adapter_class
from app.models.device import Device
from app.schemas.capabilities import validate_command
from app.schemas.device import DeviceCreate, DeviceOut, DeviceUpdate
from app.services.state_manager import StateManager

logger = logging.getLogger(__name__)


class DeviceNotFoundError(LookupError):
    pass


class DeviceService:
    def __init__(self, adapter_manager: AdapterManager, state_manager: StateManager) -> None:
        self._adapters = adapter_manager
        self._states = state_manager

    def to_out(self, device: Device) -> DeviceOut:
        out = DeviceOut.model_validate(device)
        return out.model_copy(
            update={
                "state": self._states.get_state(device.id),
                "online": self._states.is_online(device.id),
            }
        )

    async def list_devices(self, session: AsyncSession) -> list[DeviceOut]:
        devices = (await session.scalars(select(Device).order_by(Device.id))).all()
        return [self.to_out(d) for d in devices]

    async def get_device(self, session: AsyncSession, device_id: str) -> Device:
        device = await session.get(Device, device_id)
        if device is None:
            raise DeviceNotFoundError(f"找不到設備 id={device_id}")
        return device

    async def create_device(self, session: AsyncSession, payload: DeviceCreate) -> DeviceOut:
        try:
            # 建立前先擋掉未知協議(400),而非掛載時才失敗(502)
            get_adapter_class(payload.protocol)
        except AdapterError as exc:
            raise ValueError(str(exc)) from exc
        device = Device(**payload.model_dump())
        session.add(device)
        await session.commit()
        await session.refresh(device)
        await self._adapters.add_device(device)
        return self.to_out(device)

    async def update_device(
        self, session: AsyncSession, device_id: str, payload: DeviceUpdate
    ) -> DeviceOut:
        device = await self.get_device(session, device_id)
        changes = payload.model_dump(exclude_unset=True, exclude_none=True)
        connection_changed = "connection_config" in changes

        for key, value in changes.items():
            setattr(device, key, value)
        await session.commit()
        await session.refresh(device)

        if connection_changed:
            # 連線設定變更需重新接入(重新訂閱 / 重建 miio 連線)
            await self._adapters.remove_device(device)
            await self._adapters.add_device(device)
        return self.to_out(device)

    async def delete_device(self, session: AsyncSession, device_id: str) -> None:
        device = await self.get_device(session, device_id)
        await self._adapters.remove_device(device)
        await self._states.remove_device(device_id)
        await session.delete(device)
        await session.commit()

    async def send_command(
        self, session: AsyncSession, device_id: str, params: dict
    ) -> dict:
        device = await self.get_device(session, device_id)
        validated = validate_command(device.type, params)
        await self._adapters.send_command(device, validated)
        return validated

    async def attach_existing_devices(self, session: AsyncSession) -> None:
        """應用啟動時把 DB 內既有設備全部掛上對應 adapter。"""
        devices = (await session.scalars(select(Device))).all()
        for device in devices:
            try:
                await self._adapters.add_device(device)
            except Exception:  # noqa: BLE001  單一設備失敗不影響其他設備
                logger.exception("掛載設備失敗 id=%s", device.id)
