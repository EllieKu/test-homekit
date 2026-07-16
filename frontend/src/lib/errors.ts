/** 將 unknown 錯誤縮窄為使用者可讀的訊息字串。 */
export function getErrorMessage(error: unknown, fallback: string): string {
  return error instanceof Error ? error.message : fallback
}
