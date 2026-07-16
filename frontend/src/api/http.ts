import type { ApiResponse } from '../types'

/** 統一處理後端 envelope 的 fetch 包裝;失敗時丟出帶後端錯誤訊息的 Error。 */
export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })

  let body: ApiResponse<T> | null = null
  try {
    body = (await response.json()) as ApiResponse<T>
  } catch {
    // 非 JSON 回應(例如 proxy 錯誤頁)走下方統一錯誤處理
  }

  if (!response.ok || !body?.success) {
    throw new Error(body?.error ?? `請求失敗 (HTTP ${response.status})`)
  }
  return body.data as T
}
