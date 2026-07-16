# Frontend(Vue 3)

Vue 3 + Vite + Pinia 前端:透過 REST API 操作設備、WebSocket 接收即時狀態推送。整體架構見[根目錄 README](../README.md#架構總覽)。

## 首次安裝

```powershell
npm install
```

## 啟動

```powershell
npm run dev
```

預設服務於 http://localhost:5173,需搭配後端 API 一起跑(見 [backend/README.md](../backend/README.md))。

## 其他指令

```powershell
npm run typecheck   # vue-tsc --noEmit
npm run build       # 型別檢查 + vite build
npm run preview     # 預覽打包結果
```

## 專案結構

```
frontend/
└── src/
    ├── stores/devices.ts           # Pinia:設備清單 + 即時狀態
    ├── composables/useDeviceWs.ts  # WS 自動重連
    ├── api/                        # REST API 呼叫封裝
    ├── lib/errors.ts               # 錯誤處理
    ├── views/DevicesView.vue       # 主畫面
    └── components/devices/         # 卡片、表單、依 capability 動態渲染的控制面板
```
