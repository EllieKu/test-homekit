import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import * as api from '../api/devices'
import { getErrorMessage } from '../lib/errors'
import type {
  Device,
  DevicePayload,
  DeviceState,
  DeviceTypeSpec,
  WsStateMessage,
} from '../types'

export const useDevicesStore = defineStore('devices', () => {
  const devices = ref<Device[]>([])
  const deviceTypes = ref<Record<string, DeviceTypeSpec>>({})
  const protocols = ref<string[]>([])
  const isLoading = ref(false)
  const errorMessage = ref<string | null>(null)

  const onlineCount = computed(() => devices.value.filter((d) => d.online).length)

  function patchDevice(id: string, patch: (device: Device) => Device): void {
    devices.value = devices.value.map((d) => (d.id === id ? patch(d) : d))
  }

  async function loadAll(): Promise<void> {
    isLoading.value = true
    errorMessage.value = null
    try {
      const [deviceList, types, protocolList] = await Promise.all([
        api.fetchDevices(),
        api.fetchDeviceTypes(),
        api.fetchProtocols(),
      ])
      devices.value = deviceList
      deviceTypes.value = types
      protocols.value = protocolList
    } catch (error) {
      errorMessage.value = getErrorMessage(error, '載入失敗')
    } finally {
      isLoading.value = false
    }
  }

  async function create(payload: DevicePayload): Promise<Device> {
    const device = await api.createDevice(payload)
    devices.value = [...devices.value, device]
    return device
  }

  async function update(
    id: string,
    payload: Partial<Pick<DevicePayload, 'name' | 'connection_config'>>,
  ): Promise<Device> {
    const updated = await api.updateDevice(id, payload)
    patchDevice(id, () => updated)
    return updated
  }

  async function remove(id: string): Promise<void> {
    await api.deleteDevice(id)
    devices.value = devices.value.filter((d) => d.id !== id)
  }

  async function sendCommand(id: string, params: DeviceState): Promise<void> {
    const validated = await api.sendCommand(id, params)
    // 立即反映到畫面;設備實際回報後 WS 會再同步一次
    patchDevice(id, (d) => ({ ...d, state: { ...d.state, ...validated } }))
  }

  function applyWsMessage(message: WsStateMessage): void {
    if (message.deleted) {
      devices.value = devices.value.filter((d) => d.id !== message.device_id)
      return
    }
    patchDevice(message.device_id, (d) => ({
      ...d,
      state: { ...d.state, ...(message.state ?? {}) },
      online: message.online ?? d.online,
    }))
  }

  return {
    devices,
    deviceTypes,
    protocols,
    isLoading,
    errorMessage,
    onlineCount,
    loadAll,
    create,
    update,
    remove,
    sendCommand,
    applyWsMessage,
  }
})
