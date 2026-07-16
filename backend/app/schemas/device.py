"""設備 CRUD 與 API 回應的 Pydantic schema。"""
from datetime import datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.capabilities import DEVICE_TYPES

SENSITIVE_CONFIG_KEYS = {"token", "password", "secret"}

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """統一的 API 回應 envelope。"""

    success: bool = True
    data: T | None = None
    error: str | None = None


class DeviceBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    type: str
    protocol: str
    connection_config: dict[str, Any] = Field(default_factory=dict)

    @field_validator("type")
    @classmethod
    def _known_type(cls, v: str) -> str:
        if v not in DEVICE_TYPES:
            raise ValueError(f"未知的設備類型: {v},支援: {sorted(DEVICE_TYPES)}")
        return v


class DeviceCreate(DeviceBase):
    pass


class DeviceUpdate(BaseModel):
    """部分更新;type/protocol 建立後不可變更,避免狀態與 adapter 錯亂。"""

    name: str | None = Field(default=None, min_length=1, max_length=100)
    connection_config: dict[str, Any] | None = None


class DeviceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    type: str
    protocol: str
    connection_config: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    # 由 StateManager 補上的即時資訊
    state: dict[str, Any] = Field(default_factory=dict)
    online: bool = False

    @field_validator("connection_config")
    @classmethod
    def _mask_secrets(cls, v: dict[str, Any]) -> dict[str, Any]:
        return {
            k: ("******" if k.lower() in SENSITIVE_CONFIG_KEYS and val else val)
            for k, val in v.items()
        }
