"""FastAPI 應用入口:組裝服務、adapter 生命週期與統一錯誤處理。"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.adapters.base import AdapterError
from app.adapters.registry import AdapterManager, load_builtin_adapters
from app.api import device_types, devices, ws
from app.config import get_settings
from app.database import async_session_maker, init_db
from app.schemas.device import ApiResponse
from app.services.device_service import DeviceNotFoundError, DeviceService
from app.services.mqtt_events import MqttEventListener
from app.services.state_manager import StateManager

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    load_builtin_adapters()

    state_manager = StateManager()
    adapter_manager = AdapterManager(on_state=state_manager.update_state)
    device_service = DeviceService(adapter_manager, state_manager)

    app.state.state_manager = state_manager
    app.state.adapter_manager = adapter_manager
    app.state.device_service = device_service

    async with async_session_maker() as session:
        await device_service.attach_existing_devices(session)

    # ESP32 等外部設備透過 {prefix}/events/{device_id} 觸發設備控制
    event_listener = MqttEventListener(device_service, async_session_maker)
    app.state.event_listener = event_listener
    await event_listener.start()

    yield
    await event_listener.stop()
    await adapter_manager.stop_all()


def _error_response(status_code: int, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ApiResponse[None](success=False, error=message).model_dump(),
    )


def create_app() -> FastAPI:
    app = FastAPI(title="Test Homekit", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(devices.router)
    app.include_router(device_types.router)
    app.include_router(ws.router)

    @app.exception_handler(DeviceNotFoundError)
    async def device_not_found(_: Request, exc: DeviceNotFoundError) -> JSONResponse:
        return _error_response(404, str(exc))

    # CommandValidationError 是 ValueError 子類,由下方 handler 一併處理(400)
    @app.exception_handler(ValueError)
    async def value_error(_: Request, exc: ValueError) -> JSONResponse:
        return _error_response(400, str(exc))

    @app.exception_handler(AdapterError)
    async def adapter_error(_: Request, exc: AdapterError) -> JSONResponse:
        return _error_response(502, str(exc))

    @app.exception_handler(RequestValidationError)
    async def request_invalid(_: Request, exc: RequestValidationError) -> JSONResponse:
        return _error_response(422, str(exc))

    @app.get("/api/health")
    async def health() -> dict[str, bool]:
        return {"ok": True}

    return app


app = create_app()
