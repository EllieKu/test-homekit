<script setup lang="ts">
const props = defineProps<{
  modelValue: boolean
  disabled?: boolean
}>()

const emit = defineEmits<{ 'update:modelValue': [value: boolean] }>()

function toggle(): void {
  if (!props.disabled) emit('update:modelValue', !props.modelValue)
}
</script>

<template>
  <button
    type="button"
    role="switch"
    class="toggle"
    :aria-checked="modelValue"
    :class="{ on: modelValue }"
    :disabled="disabled"
    @click="toggle"
  >
    <span class="knob" aria-hidden="true"></span>
  </button>
</template>

<style scoped>
.toggle {
  width: 46px;
  height: 26px;
  border-radius: 999px;
  border: none;
  padding: 3px;
  display: inline-flex;
  background: var(--color-surface-sunken);
  box-shadow: inset 0 1px 3px rgb(32 31 29 / 0.15);
  cursor: pointer;
  transition: background-color var(--duration-normal) var(--ease-out);
}

.toggle.on {
  background: var(--color-accent);
}

.toggle:disabled {
  cursor: not-allowed;
  opacity: 0.45;
}

.toggle:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 2px;
}

.knob {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #fff;
  box-shadow: 0 1px 3px rgb(32 31 29 / 0.3);
  transition: transform var(--duration-normal) var(--ease-out);
}

.toggle.on .knob {
  transform: translateX(20px);
}
</style>
