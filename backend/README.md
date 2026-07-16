# Backend(FastAPI)

FastAPI 後端:REST API + WebSocket 即時推送 + MQTT 事件監聽,負責設備狀態管理與 adapter 生命週期。整體架構見[根目錄 README](../README.md#架構總覽)。

## 首次安裝

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

## 啟動

Windows 務必用 `run.py`(而非 `python -m uvicorn`):aiomqtt 需要 `SelectorEventLoop` 的 `add_reader`/`add_writer`,但 uvicorn 在 Windows 會強制使用 `ProactorEventLoop`,所以 `run.py` 自行以 `asyncio.run` 驅動 uvicorn Server,確保跑在 `SelectorEventLoop` 上(詳見檔案內註解)。

```powershell
.venv\Scripts\python.exe run.py
```

啟動前需先有 MQTT broker 在跑(見下方)。

## MQTT broker

只有本機測試(前端、後端都在同一台機器)可用開發用 broker:

```powershell
.venv\Scripts\python.exe scripts\dev_broker.py
```

若有外部裝置(如 ESP32)要透過區網連線,改用 Mosquitto 並監聽所有介面:

```powershell
mosquitto -c mosquitto.conf
```

或用 docker(於 `backend/` 目錄下執行):

```bash
docker run -d --name mosquitto -p 1883:1883 `
  -v "${PWD}\mosquitto.conf:/mosquitto/config/mosquitto.conf" `
  eclipse-mosquitto
```

`mosquitto.conf` 預設 `allow_anonymous true`,僅供本機開發使用,不要在對外網路環境沿用。

## ESP32 事件觸發

外部觸發器(如 ESP32 實體按鈕)發布控制事件到 `homekit/events/{device_id}`,後端 `MqttEventListener` 訂閱後會代為執行對應的控制指令。開發時可用 `scripts/publish_event.py` 模擬這個觸發:

```powershell
.venv\Scripts\python.exe scripts\publish_event.py <device_id> '{"power": true}'
```

`device_id` 需對應前端新增設備後取得的 id;payload 為該設備類型支援的控制指令 JSON。

## 小米設備(xiaomi-miio)

1. 前端新增設備時選 `xiaomi-miio`,填入設備 IP 與 32 碼 token
2. 預設指令對照以常見米家電扇 / Yeelight 為準;型號差異可在 `connection_config` 以 `command_map` / `prop_map` 覆寫(見 `app/adapters/xiaomi_miio.py`)

## 其他指令

測試覆蓋率
```bash
pytest --cov=app
```

## 專案結構

```
backend/
├── run.py                  # 後端啟動入口(Windows 必用)
├── mosquitto.conf          # 開發用 Mosquitto 設定
├── app/
│   ├── main.py             # FastAPI 組裝 + lifespan + 統一錯誤 envelope
│   ├── config.py           # 設定(CORS 等)
│   ├── database.py         # SQLAlchemy async session / init
│   ├── models/              # ORM models
│   ├── schemas/
│   │   ├── capabilities.py # 設備類型能力定義(擴充點)
│   │   └── device.py       # API 用的 pydantic schema
│   ├── adapters/            # 協議接入層(擴充點)
│   ├── services/             # DeviceService、StateManager、MqttEventListener
│   └── api/                  # REST + WebSocket 路由
├── scripts/
│   ├── dev_broker.py       # 開發用 MQTT broker(amqtt)
│   └── publish_event.py    # 模擬 ESP32 觸發器,發布事件到 homekit/events/{id}
└── tests/
```
