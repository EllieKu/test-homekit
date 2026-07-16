"""設備類型能力(capability)定義與控制指令驗證。

新增設備類型:在 DEVICE_TYPES 加一個項目即可,前端會依 schema 動態渲染控制 UI,
後端 validate_command() 也會自動套用驗證,兩端都不需要改程式碼。
"""
from typing import Any

from pydantic import BaseModel


class Capability(BaseModel):
    """單一可控參數的描述。"""

    type: str  # "bool" | "int" | "enum"
    label: str
    min: int | None = None
    max: int | None = None
    options: list[str] | None = None
    unit: str | None = None


class DeviceTypeSpec(BaseModel):
    label: str
    icon: str
    # 主開關 capability 名稱(bool 型),前端據此呈現「通電中」樣式;無主開關可為 None
    primary: str | None = None
    capabilities: dict[str, Capability]


DEVICE_TYPES: dict[str, DeviceTypeSpec] = {
    "fan": DeviceTypeSpec(
        label="電扇",
        icon="fan",
        primary="power",
        capabilities={
            "power": Capability(type="bool", label="電源"),
            "speed": Capability(type="int", label="風速", min=1, max=3),
            "oscillate": Capability(type="bool", label="擺頭"),
        },
    ),
    "light": DeviceTypeSpec(
        label="電燈",
        icon="light",
        primary="power",
        capabilities={
            "power": Capability(type="bool", label="電源"),
            "brightness": Capability(type="int", label="亮度", min=0, max=100, unit="%"),
        },
    ),
}


class CommandValidationError(ValueError):
    """控制指令不符合設備類型能力定義。"""


def validate_command(device_type: str, params: dict[str, Any]) -> dict[str, Any]:
    """依設備類型的能力定義驗證控制參數,回傳正規化後的新 dict。"""
    spec = DEVICE_TYPES.get(device_type)
    if spec is None:
        raise CommandValidationError(f"未知的設備類型: {device_type}")
    if not params:
        raise CommandValidationError("控制指令不可為空")

    validated: dict[str, Any] = {}
    for key, value in params.items():
        cap = spec.capabilities.get(key)
        if cap is None:
            raise CommandValidationError(f"設備類型 {device_type} 不支援參數: {key}")
        validated[key] = _validate_value(key, cap, value)
    return validated


def _validate_value(key: str, cap: Capability, value: Any) -> Any:
    if cap.type == "bool":
        if not isinstance(value, bool):
            raise CommandValidationError(f"參數 {key} 必須是布林值")
        return value
    if cap.type == "int":
        # bool 是 int 的子類別,需明確排除
        if isinstance(value, bool) or not isinstance(value, int):
            raise CommandValidationError(f"參數 {key} 必須是整數")
        if cap.min is not None and value < cap.min:
            raise CommandValidationError(f"參數 {key} 不可小於 {cap.min}")
        if cap.max is not None and value > cap.max:
            raise CommandValidationError(f"參數 {key} 不可大於 {cap.max}")
        return value
    if cap.type == "enum":
        if cap.options is None or value not in cap.options:
            raise CommandValidationError(f"參數 {key} 必須是 {cap.options} 其中之一")
        return value
    raise CommandValidationError(f"參數 {key} 的能力型別 {cap.type} 尚未支援")
