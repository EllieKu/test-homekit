<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { getErrorMessage } from '../../lib/errors'
import { useDevicesStore } from '../../stores/devices'
import type { Device } from '../../types'

const props = defineProps<{ device: Device | null }>()
const emit = defineEmits<{ close: [] }>()

const store = useDevicesStore()
const isEdit = computed(() => props.device !== null)
const isSubmitting = ref(false)
const formError = ref<string | null>(null)

const form = reactive({
  name: props.device?.name ?? '',
  type: props.device?.type ?? Object.keys(store.deviceTypes)[0] ?? 'fan',
  protocol: props.device?.protocol ?? 'xiaomi-miio',
  ip: String(props.device?.connection_config.ip ?? ''),
  token: '',
  rawConfig: '',
})

const isMiio = computed(() => form.protocol === 'xiaomi-miio')
// 編輯模式顯示原協議(唯讀);新增模式列出所有可用協議
const selectableProtocols = computed(() =>
  isEdit.value && props.device ? [props.device.protocol] : store.protocols,
)

function buildConnectionConfig(): Record<string, unknown> {
  if (isMiio.value) {
    const config: Record<string, unknown> = { ip: form.ip.trim() }
    if (form.token.trim()) config.token = form.token.trim()
    return config
  }
  if (!form.rawConfig.trim()) return {}
  return JSON.parse(form.rawConfig) as Record<string, unknown>
}

async function submit(): Promise<void> {
  formError.value = null
  isSubmitting.value = true
  try {
    if (isEdit.value && props.device) {
      const payload: { name: string; connection_config?: Record<string, unknown> } = {
        name: form.name.trim(),
      }
      // miIO 沒填新 token 就不動連線設定,避免把遮罩值寫回去
      if (!isMiio.value || form.token.trim()) {
        payload.connection_config = buildConnectionConfig()
      }
      await store.update(props.device.id, payload)
    } else {
      await store.create({
        name: form.name.trim(),
        type: form.type,
        protocol: form.protocol,
        connection_config: buildConnectionConfig(),
      })
    }
    emit('close')
  } catch (error) {
    formError.value =
      error instanceof SyntaxError
        ? '連線設定必須是合法的 JSON'
        : getErrorMessage(error, '儲存失敗')
  } finally {
    isSubmitting.value = false
  }
}
</script>

<template>
  <div class="overlay" @click.self="emit('close')">
    <form class="modal" @submit.prevent="submit">
      <h3>{{ isEdit ? '編輯設備' : '新增設備' }}</h3>

      <div class="field">
        <label for="device-name">名稱</label>
        <input id="device-name" v-model="form.name" required maxlength="100" placeholder="例:客廳電扇" />
      </div>

      <div class="field">
        <label for="device-type">類型</label>
        <select id="device-type" v-model="form.type" :disabled="isEdit">
          <option v-for="(spec, key) in store.deviceTypes" :key="key" :value="key">
            {{ spec.label }}
          </option>
        </select>
      </div>

      <div class="field">
        <label for="device-protocol">連線協議</label>
        <select id="device-protocol" v-model="form.protocol" :disabled="isEdit">
          <option v-for="protocol in selectableProtocols" :key="protocol" :value="protocol">
            {{ protocol }}
          </option>
        </select>
      </div>

      <template v-if="isMiio">
        <div class="field">
          <label for="miio-ip">設備 IP</label>
          <input id="miio-ip" v-model="form.ip" required placeholder="192.168.1.20" />
        </div>
        <div class="field">
          <label for="miio-token">Token</label>
          <input
            id="miio-token"
            v-model="form.token"
            :required="!isEdit"
            :placeholder="isEdit ? '留空表示不變更' : '32 碼設備 token'"
            autocomplete="off"
          />
        </div>
      </template>

      <div v-else class="field">
        <label for="raw-config">連線設定(JSON)</label>
        <textarea id="raw-config" v-model="form.rawConfig" rows="3" placeholder="{}"></textarea>
      </div>

      <p v-if="formError" class="form-error" role="alert">{{ formError }}</p>

      <div class="actions">
        <button type="button" class="btn btn-ghost" @click="emit('close')">取消</button>
        <button type="submit" class="btn btn-primary" :disabled="isSubmitting">
          {{ isSubmitting ? '儲存中…' : isEdit ? '儲存' : '新增' }}
        </button>
      </div>
    </form>
  </div>
</template>

<style scoped>
.overlay {
  position: fixed;
  inset: 0;
  background: rgb(32 31 29 / 0.4);
  backdrop-filter: blur(3px);
  display: grid;
  place-items: center;
  padding: 1rem;
  z-index: 10;
}

.modal {
  width: min(420px, 100%);
  background: var(--color-surface);
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-card-hover);
  padding: 1.5rem;
  max-height: 90vh;
  overflow-y: auto;
}

.modal h3 {
  margin: 0 0 1.25rem;
  font-size: 1.2rem;
  letter-spacing: -0.01em;
}

.form-error {
  font-size: 0.85rem;
  color: var(--color-danger);
}

.actions {
  display: flex;
  justify-content: flex-end;
  gap: 0.5rem;
  margin-top: 1.25rem;
}
</style>
