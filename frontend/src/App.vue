<script setup lang="ts">
import { useDeviceWs } from './composables/useDeviceWs'
import { useDevicesStore } from './stores/devices'
import DevicesView from './views/DevicesView.vue'

const store = useDevicesStore()
const { isConnected } = useDeviceWs()
</script>

<template>
  <header class="app-header">
    <div class="brand">
      <span class="brand-mark" aria-hidden="true"></span>
      <div>
        <h1>Test Homekit</h1>
        <p class="brand-sub">家庭設備控制台</p>
      </div>
    </div>
    <div class="header-status">
      <span class="stat">
        <strong>{{ store.onlineCount }}</strong> / {{ store.devices.length }} 台在線
      </span>
      <span class="ws-pill" :class="{ connected: isConnected }">
        <span class="ws-dot" aria-hidden="true"></span>
        {{ isConnected ? '即時同步中' : '連線中斷' }}
      </span>
    </div>
  </header>
  <main>
    <DevicesView />
  </main>
</template>

<style scoped>
.app-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  max-width: 1080px;
  margin: 0 auto;
  padding: 2rem 1.5rem 0.5rem;
}

.brand {
  display: flex;
  align-items: center;
  gap: 0.9rem;
}

.brand-mark {
  width: 42px;
  height: 42px;
  border-radius: 14px;
  background: linear-gradient(135deg, var(--color-accent), #14b8a6);
  box-shadow: 0 8px 20px rgb(15 118 110 / 0.35);
}

.brand h1 {
  margin: 0;
  font-size: 1.35rem;
  letter-spacing: -0.02em;
}

.brand-sub {
  margin: 0;
  font-size: 0.85rem;
  color: var(--color-text-soft);
}

.header-status {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.stat {
  font-size: 0.9rem;
  color: var(--color-text-soft);
}

.stat strong {
  color: var(--color-accent);
  font-size: 1.05rem;
}

.ws-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.35rem 0.8rem;
  border-radius: 999px;
  font-size: 0.8rem;
  font-weight: 600;
  background: var(--color-surface-sunken);
  color: var(--color-text-soft);
  transition: background-color var(--duration-normal) var(--ease-out);
}

.ws-pill.connected {
  background: var(--color-accent-soft);
  color: var(--color-accent-strong);
}

.ws-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--color-offline);
}

.ws-pill.connected .ws-dot {
  background: var(--color-accent);
  box-shadow: 0 0 0 3px rgb(15 118 110 / 0.2);
}
</style>
