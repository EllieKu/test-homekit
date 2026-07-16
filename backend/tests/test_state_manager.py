"""StateManager 狀態快取與廣播的單元測試。"""
import json
from typing import Any

from app.services.state_manager import StateManager


class FakeWebSocket:
    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []
        self.accepted = False

    async def accept(self) -> None:
        self.accepted = True

    async def send_text(self, payload: str) -> None:
        self.sent.append(json.loads(payload))


class DeadWebSocket(FakeWebSocket):
    async def send_text(self, payload: str) -> None:
        raise RuntimeError("connection closed")


async def test_update_state_merges_partial_state():
    manager = StateManager()

    await manager.update_state("1", {"power": True}, True)
    await manager.update_state("1", {"speed": 2}, True)

    assert manager.get_state("1") == {"power": True, "speed": 2}
    assert manager.is_online("1")


async def test_broadcasts_to_connected_clients():
    manager = StateManager()
    ws = FakeWebSocket()
    await manager.connect(ws)  # type: ignore[arg-type]

    await manager.update_state("1", {"power": True}, True)

    assert ws.accepted
    assert ws.sent == [{"device_id": "1", "state": {"power": True}, "online": True}]


async def test_skips_broadcast_when_state_unchanged():
    manager = StateManager()
    ws = FakeWebSocket()
    await manager.connect(ws)  # type: ignore[arg-type]

    await manager.update_state("1", {"power": True}, True)
    await manager.update_state("1", {"power": True}, True)

    assert len(ws.sent) == 1


async def test_new_connection_receives_snapshot():
    manager = StateManager()
    await manager.update_state("1", {"power": True}, True)

    ws = FakeWebSocket()
    await manager.connect(ws)  # type: ignore[arg-type]

    assert ws.sent == [{"device_id": "1", "state": {"power": True}, "online": True}]


async def test_dead_connection_is_removed():
    manager = StateManager()
    dead, alive = DeadWebSocket(), FakeWebSocket()
    await manager.connect(dead)  # type: ignore[arg-type]
    await manager.connect(alive)  # type: ignore[arg-type]

    await manager.update_state("1", {"power": True}, True)
    await manager.update_state("1", {"power": False}, True)

    assert len(alive.sent) == 2
    assert manager._connections == {alive}


async def test_remove_device_clears_state_and_notifies():
    manager = StateManager()
    ws = FakeWebSocket()
    await manager.connect(ws)  # type: ignore[arg-type]
    await manager.update_state("1", {"power": True}, True)

    await manager.remove_device("1")

    assert manager.get_state("1") == {}
    assert not manager.is_online("1")
    assert ws.sent[-1] == {"device_id": "1", "deleted": True}
