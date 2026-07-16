<script setup lang="ts">
import { ref, watch } from 'vue'

const props = defineProps<{
  modelValue: number
  min: number
  max: number
  disabled?: boolean
}>()

const emit = defineEmits<{ 'update:modelValue': [value: number] }>()

// 拖曳中只更新本地顯示值,放開(change)才送出指令,避免指令洗版
const localValue = ref(props.modelValue)

watch(
  () => props.modelValue,
  (value) => {
    localValue.value = value
  },
)

function onInput(event: Event): void {
  localValue.value = Number((event.target as HTMLInputElement).value)
}

function onChange(): void {
  emit('update:modelValue', localValue.value)
}
</script>

<template>
  <div class="slider">
    <input
      type="range"
      :min="min"
      :max="max"
      :value="localValue"
      :disabled="disabled"
      @input="onInput"
      @change="onChange"
    />
    <span class="value">{{ localValue }}</span>
  </div>
</template>

<style scoped>
.slider {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  flex: 1;
  min-width: 0;
}

.value {
  min-width: 2.6rem;
  text-align: right;
  font-variant-numeric: tabular-nums;
  font-weight: 600;
  font-size: 0.9rem;
}

input[type='range'] {
  flex: 1;
  min-width: 0;
  appearance: none;
  height: 6px;
  border-radius: 999px;
  background: var(--color-surface-sunken);
  box-shadow: inset 0 1px 2px rgb(32 31 29 / 0.12);
  cursor: pointer;
}

input[type='range']:disabled {
  cursor: not-allowed;
  opacity: 0.45;
}

input[type='range']::-webkit-slider-thumb {
  appearance: none;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: var(--color-accent);
  border: 3px solid #fff;
  box-shadow: 0 1px 4px rgb(32 31 29 / 0.3);
  transition: transform var(--duration-fast) var(--ease-out);
}

input[type='range']::-webkit-slider-thumb:hover {
  transform: scale(1.15);
}

input[type='range']::-moz-range-thumb {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: var(--color-accent);
  border: 3px solid #fff;
  box-shadow: 0 1px 4px rgb(32 31 29 / 0.3);
}

input[type='range']:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 3px;
}
</style>
