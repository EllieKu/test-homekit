"""設備 CRUD 與控制指令 API。"""
from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_device_service
from app.database import get_session
from app.schemas.device import ApiResponse, DeviceCreate, DeviceOut, DeviceUpdate
from app.services.device_service import DeviceService

router = APIRouter(prefix="/api/devices", tags=["devices"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
ServiceDep = Annotated[DeviceService, Depends(get_device_service)]


@router.get("", response_model=ApiResponse[list[DeviceOut]])
async def list_devices(session: SessionDep, service: ServiceDep):
    return ApiResponse(data=await service.list_devices(session))


@router.post(
    "", response_model=ApiResponse[DeviceOut], status_code=status.HTTP_201_CREATED
)
async def create_device(payload: DeviceCreate, session: SessionDep, service: ServiceDep):
    return ApiResponse(data=await service.create_device(session, payload))


@router.get("/{device_id}", response_model=ApiResponse[DeviceOut])
async def get_device(device_id: str, session: SessionDep, service: ServiceDep):
    device = await service.get_device(session, device_id)
    return ApiResponse(data=service.to_out(device))


@router.put("/{device_id}", response_model=ApiResponse[DeviceOut])
async def update_device(
    device_id: str, payload: DeviceUpdate, session: SessionDep, service: ServiceDep
):
    return ApiResponse(data=await service.update_device(session, device_id, payload))


@router.delete("/{device_id}", response_model=ApiResponse[None])
async def delete_device(device_id: str, session: SessionDep, service: ServiceDep):
    await service.delete_device(session, device_id)
    return ApiResponse()


@router.post("/{device_id}/commands", response_model=ApiResponse[dict[str, Any]])
async def send_command(
    device_id: str,
    session: SessionDep,
    service: ServiceDep,
    params: Annotated[dict[str, Any], Body()],
):
    return ApiResponse(data=await service.send_command(session, device_id, params))
