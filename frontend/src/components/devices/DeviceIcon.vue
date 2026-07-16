<script setup lang="ts">
defineProps<{ icon: string }>()
</script>

<template>
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <template v-if="icon === 'fan'">
      <circle cx="12" cy="12" r="2" />
      <path d="M12 10c0-3.5 1.5-6 3.5-6S19 6 17 8.5C15.8 10 13.5 10 12 10Z" />
      <path d="M10 12c-3.5 0-6-1.5-6-3.5S6 5 8.5 7C10 8.2 10 10.5 10 12Z" transform="rotate(120 12 12)" />
      <path d="M10 12c-3.5 0-6-1.5-6-3.5S6 5 8.5 7C10 8.2 10 10.5 10 12Z" transform="rotate(240 12 12)" />
    </template>
    <template v-else-if="icon === 'light'">
      <path d="M9 18h6" />
      <path d="M10 21h4" />
      <path d="M12 3a6 6 0 0 0-4 10.5c.8.7 1.3 1.5 1.5 2.5h5c.2-1 .7-1.8 1.5-2.5A6 6 0 0 0 12 3Z" />
    </template>
    <template v-else>
      <rect x="5" y="5" width="14" height="14" rx="3" />
      <circle cx="12" cy="12" r="2.5" />
    </template>
  </svg>
</template>
