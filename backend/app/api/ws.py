"""WebSocket:設備狀態即時推送。"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(tags=["ws"])


@router.websocket("/ws/devices")
async def device_states(websocket: WebSocket) -> None:
    state_manager = websocket.app.state.state_manager
    await state_manager.connect(websocket)
    try:
        while True:
            # 目前為單向推送;收訊只用來偵測斷線
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await state_manager.disconnect(websocket)
