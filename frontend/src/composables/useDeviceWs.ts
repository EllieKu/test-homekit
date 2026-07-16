import { onBeforeUnmount, onMounted, ref, type Ref } from 'vue'
import { useDevicesStore } from '../stores/devices'
import type { WsStateMessage } from '../types'

const RECONNECT_DELAY_MS = 3000
const KEEPALIVE_INTERVAL_MS = 30000

/** 連線後端 WebSocket 接收設備狀態推送,斷線自動重連。 */
export function useDeviceWs(): { isConnected: Ref<boolean> } {
  const store = useDevicesStore()
  const isConnected = ref(false)

  let socket: WebSocket | null = null
  let reconnectTimer: number | undefined
  let keepaliveTimer: number | undefined
  let isDisposed = false

  function connect(): void {
    const scheme = location.protocol === 'https:' ? 'wss' : 'ws'
    socket = new WebSocket(`${scheme}://${location.host}/ws/devices`)

    socket.onopen = () => {
      isConnected.value = true
      keepaliveTimer = window.setInterval(() => {
        socket?.send('ping')
      }, KEEPALIVE_INTERVAL_MS)
    }

    socket.onmessage = (event: MessageEvent<string>) => {
      try {
        store.applyWsMessage(JSON.parse(event.data) as WsStateMessage)
      } catch {
        // 忽略格式錯誤的訊息
      }
    }

    socket.onclose = () => {
      isConnected.value = false
      window.clearInterval(keepaliveTimer)
      if (!isDisposed) {
        reconnectTimer = window.setTimeout(connect, RECONNECT_DELAY_MS)
      }
    }
  }

  onMounted(connect)

  onBeforeUnmount(() => {
    isDisposed = true
    window.clearTimeout(reconnectTimer)
    window.clearInterval(keepaliveTimer)
    socket?.close()
  })

  return { isConnected }
}
