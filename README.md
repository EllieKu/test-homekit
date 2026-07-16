# Test Homekit

物聯網設備控制系統:Vue 3 前端 + FastAPI 後端 + MQTT,支援多品牌設備(小米 miIO),設備狀態透過 WebSocket 即時推送;MQTT 作為 ESP32 等外部觸發器的事件匯流排。

## 架構總覽

```
miIO 輪詢  ───┐
              ├→ Adapter → StateManager(狀態快取)→ WebSocket 廣播 → Vue 前端
前端控制指令 → REST API → capability 驗證 → Adapter ──┘         ↑
ESP32 事件 → MQTT broker → MqttEventListener ───────────────────┘(homekit/events/{id})
```

兩個獨立擴充軸:

| 軸 | 位置 | 新增方式 |
|----|------|---------|
| 設備類型(fan/light…) | `backend/app/schemas/capabilities.py` 的 `DEVICE_TYPES` | 加一個項目,前端 UI 與後端驗證自動生效 |
| 品牌協議(xiaomi-mii) | `backend/app/adapters/` | 新增一個 `BaseAdapter` 子類 + `@register`,啟動時自動掃描載入,不需改其他檔案 |

## 專案結構

```
backend/   # FastAPI 後端 + MQTT 事件監聽,詳見 backend/README.md
frontend/  # Vue 3 前端,詳見 frontend/README.md
```

## 開發環境啟動

需要三個終端(皆在專案根目錄):

```powershell
# 1. MQTT broker(開發用,僅本機測試適用;正式/區網設定見 backend/README.md)
cd backend; .venv\Scripts\python.exe scripts\dev_broker.py

# 2. 後端 API(首次安裝與細節見 backend/README.md)
cd backend; .venv\Scripts\python.exe run.py

# 3. 前端(首次安裝與細節見 frontend/README.md;預設 http://localhost:5173)
cd frontend; npm run dev
```

各自的首次安裝、啟動細節、測試與專案結構請見 [backend/README.md](backend/README.md) 與 [frontend/README.md](frontend/README.md)。

## ESP32 事件觸發

外部觸發器(如 ESP32 實體按鈕)發布控制事件到 `homekit/events/{device_id}`,後端 `MqttEventListener` 訂閱後會代為執行對應的控制指令。模擬觸發的方式見 [backend/README.md](backend/README.md#esp32-事件觸發)。
