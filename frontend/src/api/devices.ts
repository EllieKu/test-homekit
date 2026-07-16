import type { Device, DevicePayload, DeviceState, DeviceTypeSpec } from '../types'
import { request } from './http'

export function fetchDevices(): Promise<Device[]> {
  return request<Device[]>('/api/devices')
}

export function fetchDeviceTypes(): Promise<Record<string, DeviceTypeSpec>> {
  return request<Record<string, DeviceTypeSpec>>('/api/device-types')
}

export function fetchProtocols(): Promise<string[]> {
  return request<string[]>('/api/protocols')
}

export function createDevice(payload: DevicePayload): Promise<Device> {
  return request<Device>('/api/devices', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function updateDevice(
  id: string,
  payload: Partial<Pick<DevicePayload, 'name' | 'connection_config'>>,
): Promise<Device> {
  return request<Device>(`/api/devices/${id}`, {
    method: 'PUT',
    body: JSON.stringify(payload),
  })
}

export function deleteDevice(id: string): Promise<null> {
  return request<null>(`/api/devices/${id}`, { method: 'DELETE' })
}

export function sendCommand(id: string, params: DeviceState): Promise<DeviceState> {
  return request<DeviceState>(`/api/devices/${id}/commands`, {
    method: 'POST',
    body: JSON.stringify(params),
  })
}
