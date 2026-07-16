"""設備類型能力 schema 與支援協議清單,供前端動態渲染。"""
from fastapi import APIRouter

from app.adapters.registry import available_protocols
from app.schemas.capabilities import DEVICE_TYPES, DeviceTypeSpec
from app.schemas.device import ApiResponse

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/device-types", response_model=ApiResponse[dict[str, DeviceTypeSpec]])
async def list_device_types():
    return ApiResponse(data=DEVICE_TYPES)


@router.get("/protocols", response_model=ApiResponse[list[str]])
async def list_protocols():
    return ApiResponse(data=available_protocols())
