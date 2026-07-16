<script setup lang="ts">
import { computed, ref } from 'vue'
import { getErrorMessage } from '../../../lib/errors'
import { useDevicesStore } from '../../../stores/devices'
import type { Device } from '../../../types'
import SliderControl from './SliderControl.vue'
import ToggleControl from './ToggleControl.vue'

const props = defineProps<{ device: Device }>()

const store = useDevicesStore()
const commandError = ref<string | null>(null)

const capabilities = computed(
  () => store.deviceTypes[props.device.type]?.capabilities ?? {},
)

async function send(key: string, value: boolean | number | string): Promise<void> {
  commandError.value = null
  try {
    await store.sendCommand(props.device.id, { [key]: value })
  } catch (error) {
    commandError.value = getErrorMessage(error, '指令送出失敗')
  }
}
</script>

<template>
  <div class="control-panel">
    <div
      v-for="(cap, key) in capabilities"
      :key="key"
      class="control-row"
    >
      <span class="control-label">{{ cap.label }}</span>

      <ToggleControl
        v-if="cap.type === 'bool'"
        :model-value="Boolean(device.state[key])"
        :disabled="!device.online"
        @update:model-value="send(key, $event)"
      />

      <template v-else-if="cap.type === 'int'">
        <SliderControl
          :model-value="Number(device.state[key] ?? cap.min ?? 0)"
          :min="cap.min ?? 0"
          :max="cap.max ?? 100"
          :disabled="!device.online"
          @update:model-value="send(key, $event)"
        />
        <span v-if="cap.unit" class="unit">{{ cap.unit }}</span>
      </template>

      <select
        v-else-if="cap.type === 'enum'"
        class="enum-select"
        :value="String(device.state[key] ?? '')"
        :disabled="!device.online"
        @change="send(key, ($event.target as HTMLSelectElement).value)"
      >
        <option v-for="option in cap.options ?? []" :key="option" :value="option">
          {{ option }}
        </option>
      </select>
    </div>

    <p v-if="commandError" class="command-error" role="alert">{{ commandError }}</p>
  </div>
</template>

<style scoped>
.control-panel {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.control-row {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.control-label {
  width: 3.5rem;
  flex-shrink: 0;
  font-size: 0.9rem;
  color: var(--color-text-soft);
}

.unit {
  font-size: 0.8rem;
  color: var(--color-text-soft);
}

.enum-select {
  flex: 1;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-control);
  padding: 0.4rem 0.6rem;
  background: var(--color-surface);
  font-family: inherit;
}

.command-error {
  margin: 0;
  font-size: 0.8rem;
  color: var(--color-danger);
}
</style>
