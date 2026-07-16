/** 與後端 schemas 對應的型別定義。 */

export interface ApiResponse<T> {
  success: boolean
  data: T | null
  error: string | null
}

export interface Capability {
  type: 'bool' | 'int' | 'enum'
  label: string
  min?: number | null
  max?: number | null
  options?: string[] | null
  unit?: string | null
}

export interface DeviceTypeSpec {
  label: string
  icon: string
  /** 主開關 capability 名稱(bool 型),用於「通電中」樣式;無主開關為 null */
  primary?: string | null
  capabilities: Record<string, Capability>
}

export type DeviceState = Record<string, boolean | number | string>

export interface Device {
  id: string
  name: string
  type: string
  protocol: string
  connection_config: Record<string, unknown>
  state: DeviceState
  online: boolean
  created_at: string
  updated_at: string
}

export interface DevicePayload {
  name: string
  type: string
  protocol: string
  connection_config: Record<string, unknown>
}

export interface WsStateMessage {
  device_id: string
  state?: DeviceState
  online?: boolean
  deleted?: boolean
}
