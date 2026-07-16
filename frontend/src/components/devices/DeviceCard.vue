<script setup lang="ts">
import { computed, ref } from 'vue'
import { getErrorMessage } from '../../lib/errors'
import { useDevicesStore } from '../../stores/devices'
import type { Device } from '../../types'
import DeviceIcon from './DeviceIcon.vue'
import ControlPanel from './controls/ControlPanel.vue'

const props = defineProps<{ device: Device }>()
const emit = defineEmits<{ edit: [] }>()

const store = useDevicesStore()
const deleteError = ref<string | null>(null)
const isConfirmingDelete = ref(false)

const typeSpec = computed(() => store.deviceTypes[props.device.type])
const isPoweredOn = computed(() => {
  const primaryKey = typeSpec.value?.primary
  return Boolean(primaryKey && props.device.online && props.device.state[primaryKey] === true)
})

async function confirmDelete(): Promise<void> {
  deleteError.value = null
  try {
    await store.remove(props.device.id)
  } catch (error) {
    deleteError.value = getErrorMessage(error, '刪除失敗')
    isConfirmingDelete.value = false
  }
}
</script>

<template>
  <article class="device-card" :class="{ offline: !device.online, powered: isPoweredOn }">
    <header class="card-header">
      <span class="icon-tile" aria-hidden="true">
        <DeviceIcon :icon="typeSpec?.icon ?? device.type" />
      </span>
      <div class="title-block">
        <h3>{{ device.name }}</h3>
        <p>
          {{ typeSpec?.label ?? device.type }} ·
          <span class="protocol">{{ device.protocol }}</span>
        </p>
      </div>
      <span class="online-badge" :class="{ on: device.online }">
        {{ device.online ? '在線' : '離線' }}
      </span>
    </header>

    <ControlPanel :device="device" />

    <footer class="card-footer">
      <template v-if="isConfirmingDelete">
        <span class="confirm-text">確定刪除?</span>
        <button type="button" class="btn btn-danger" @click="confirmDelete">刪除</button>
        <button type="button" class="btn btn-ghost" @click="isConfirmingDelete = false">
          取消
        </button>
      </template>
      <template v-else>
        <button type="button" class="btn btn-ghost" @click="emit('edit')">編輯</button>
        <button type="button" class="btn btn-danger" @click="isConfirmingDelete = true">
          刪除
        </button>
      </template>
    </footer>
    <p v-if="deleteError" class="delete-error" role="alert">{{ deleteError }}</p>
  </article>
</template>

<style scoped>
.device-card {
  display: flex;
  flex-direction: column;
  gap: 1.1rem;
  background: var(--color-surface);
  border-radius: var(--radius-card);
  border-top: 3px solid transparent;
  padding: 1.25rem 1.25rem 0.9rem;
  box-shadow: var(--shadow-card);
  transition:
    box-shadow var(--duration-normal) var(--ease-out),
    transform var(--duration-normal) var(--ease-out),
    border-color var(--duration-normal) var(--ease-out);
}

.device-card:hover {
  box-shadow: var(--shadow-card-hover);
  transform: translateY(-2px);
}

.device-card.powered {
  border-top-color: var(--color-accent);
}

.device-card.offline {
  filter: saturate(0.35);
}

.card-header {
  display: flex;
  align-items: center;
  gap: 0.85rem;
}

.icon-tile {
  width: 44px;
  height: 44px;
  flex-shrink: 0;
  display: grid;
  place-items: center;
  border-radius: 13px;
  background: var(--color-accent-soft);
  color: var(--color-accent-strong);
}

.icon-tile svg {
  width: 24px;
  height: 24px;
}

.offline .icon-tile {
  background: var(--color-surface-sunken);
  color: var(--color-offline);
}

.title-block {
  flex: 1;
  min-width: 0;
}

.title-block h3 {
  margin: 0;
  font-size: 1.05rem;
  letter-spacing: -0.01em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.title-block p {
  margin: 0;
  font-size: 0.8rem;
  color: var(--color-text-soft);
}

.protocol {
  font-family: ui-monospace, 'Cascadia Code', monospace;
  font-size: 0.75rem;
}

.online-badge {
  font-size: 0.75rem;
  font-weight: 700;
  padding: 0.2rem 0.6rem;
  border-radius: 999px;
  background: var(--color-surface-sunken);
  color: var(--color-text-soft);
}

.online-badge.on {
  background: var(--color-accent-soft);
  color: var(--color-accent-strong);
}

.card-footer {
  display: flex;
  justify-content: flex-end;
  align-items: center;
  gap: 0.35rem;
  border-top: 1px solid var(--color-border);
  padding-top: 0.6rem;
  margin-top: auto;
}

.confirm-text {
  font-size: 0.85rem;
  color: var(--color-danger);
  margin-right: auto;
}

.delete-error {
  margin: 0;
  font-size: 0.8rem;
  color: var(--color-danger);
}
</style>
