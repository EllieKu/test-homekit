"""設備 CRUD 與控制 API 的整合測試(使用 FakeAdapter,不需外部服務)。"""
from tests.conftest import fake_adapter

FAN_PAYLOAD = {
    "name": "客廳電扇",
    "type": "fan",
    "protocol": "fake",
    "connection_config": {},
}


async def create_fan(client) -> dict:
    response = await client.post("/api/devices", json=FAN_PAYLOAD)
    assert response.status_code == 201
    return response.json()["data"]


class TestDeviceCrud:
    async def test_create_returns_device_with_envelope(self, client):
        response = await client.post("/api/devices", json=FAN_PAYLOAD)

        assert response.status_code == 201
        body = response.json()
        assert body["success"] is True
        assert body["error"] is None
        assert body["data"]["name"] == "客廳電扇"
        assert body["data"]["type"] == "fan"
        assert body["data"]["online"] is True  # FakeAdapter 掛載後立即回報

    async def test_create_rejects_unknown_device_type(self, client):
        response = await client.post(
            "/api/devices", json={**FAN_PAYLOAD, "type": "toaster"}
        )

        assert response.status_code == 422
        assert response.json()["success"] is False

    async def test_create_rejects_unknown_protocol(self, client):
        response = await client.post(
            "/api/devices", json={**FAN_PAYLOAD, "protocol": "zigbee"}
        )

        assert response.status_code == 400
        assert "未知的協議" in response.json()["error"]

    async def test_list_returns_created_devices(self, client):
        await create_fan(client)
        await create_fan(client)

        response = await client.get("/api/devices")

        assert response.status_code == 200
        assert len(response.json()["data"]) == 2

    async def test_get_returns_single_device(self, client):
        device = await create_fan(client)

        response = await client.get(f"/api/devices/{device['id']}")

        assert response.status_code == 200
        assert response.json()["data"]["id"] == device["id"]

    async def test_get_missing_device_returns_404(self, client):
        response = await client.get("/api/devices/999")

        assert response.status_code == 404
        assert response.json()["success"] is False

    async def test_update_changes_name(self, client):
        device = await create_fan(client)

        response = await client.put(
            f"/api/devices/{device['id']}", json={"name": "書房電扇"}
        )

        assert response.status_code == 200
        assert response.json()["data"]["name"] == "書房電扇"

    async def test_update_connection_config_reattaches_device(self, client):
        device = await create_fan(client)
        adapter = fake_adapter()
        assert device["id"] in adapter.devices

        response = await client.put(
            f"/api/devices/{device['id']}",
            json={"connection_config": {"topic": "custom"}},
        )

        assert response.status_code == 200
        assert adapter.devices[device["id"]].connection_config == {"topic": "custom"}

    async def test_delete_removes_device(self, client):
        device = await create_fan(client)

        response = await client.delete(f"/api/devices/{device['id']}")
        assert response.status_code == 200

        response = await client.get(f"/api/devices/{device['id']}")
        assert response.status_code == 404
        assert fake_adapter().devices == {}

    async def test_sensitive_config_is_masked_in_response(self, client):
        payload = {
            **FAN_PAYLOAD,
            "connection_config": {"ip": "192.168.1.10", "token": "super-secret"},
        }

        response = await client.post("/api/devices", json=payload)

        config = response.json()["data"]["connection_config"]
        assert config["token"] == "******"
        assert config["ip"] == "192.168.1.10"


class TestDeviceCommands:
    async def test_command_is_dispatched_to_adapter(self, client):
        device = await create_fan(client)

        response = await client.post(
            f"/api/devices/{device['id']}/commands", json={"power": True, "speed": 3}
        )

        assert response.status_code == 200
        assert fake_adapter().commands == [(device["id"], {"power": True, "speed": 3})]

    async def test_command_updates_cached_state(self, client):
        device = await create_fan(client)

        await client.post(f"/api/devices/{device['id']}/commands", json={"speed": 2})

        response = await client.get(f"/api/devices/{device['id']}")
        assert response.json()["data"]["state"]["speed"] == 2

    async def test_invalid_command_returns_400(self, client):
        device = await create_fan(client)

        response = await client.post(
            f"/api/devices/{device['id']}/commands", json={"speed": 99}
        )

        assert response.status_code == 400
        assert "不可大於" in response.json()["error"]
        assert fake_adapter().commands == []

    async def test_command_to_missing_device_returns_404(self, client):
        response = await client.post("/api/devices/999/commands", json={"power": True})

        assert response.status_code == 404


class TestMetaEndpoints:
    async def test_device_types_expose_capabilities(self, client):
        response = await client.get("/api/device-types")

        data = response.json()["data"]
        assert "fan" in data and "light" in data
        assert data["fan"]["capabilities"]["speed"]["min"] == 1
        assert data["fan"]["capabilities"]["speed"]["max"] == 3

    async def test_protocols_include_builtin_adapters(self, client):
        response = await client.get("/api/protocols")

        protocols = response.json()["data"]
        assert "xiaomi-miio" in protocols
