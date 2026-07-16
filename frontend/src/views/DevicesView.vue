<script setup lang="ts">
import { onMounted, ref } from 'vue'
import DeviceCard from '../components/devices/DeviceCard.vue'
import DeviceFormModal from '../components/devices/DeviceFormModal.vue'
import { useDevicesStore } from '../stores/devices'
import type { Device } from '../types'

const store = useDevicesStore()
const isFormOpen = ref(false)
const editingDevice = ref<Device | null>(null)

function openCreate(): void {
  editingDevice.value = null
  isFormOpen.value = true
}

function openEdit(device: Device): void {
  editingDevice.value = device
  isFormOpen.value = true
}

onMounted(() => {
  void store.loadAll()
})
</script>

<template>
  <section class="devices-view">
    <div class="toolbar">
      <h2>我的設備</h2>
      <button type="button" class="btn btn-primary" @click="openCreate">
        ＋ 新增設備
      </button>
    </div>

    <p v-if="store.errorMessage" class="error-banner" role="alert">
      {{ store.errorMessage }}
    </p>

    <p v-if="store.isLoading" class="hint">載入中…</p>

    <div v-else-if="store.devices.length === 0" class="empty-state">
      <p class="empty-title">還沒有任何設備</p>
      <p class="hint">點「新增設備」把電扇、電燈加進來,即可從這裡遠端控制。</p>
    </div>

    <div v-else class="device-grid">
      <DeviceCard
        v-for="device in store.devices"
        :key="device.id"
        :device="device"
        @edit="openEdit(device)"
      />
    </div>

    <DeviceFormModal
      v-if="isFormOpen"
      :device="editingDevice"
      @close="isFormOpen = false"
    />
  </section>
</template>

<style scoped>
.devices-view {
  max-width: 1080px;
  margin: 0 auto;
  padding: 1rem 1.5rem 4rem;
}

.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 1.25rem;
}

.toolbar h2 {
  margin: 0;
  font-size: 1.1rem;
  color: var(--color-text-soft);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.error-banner {
  background: var(--color-danger-soft);
  color: var(--color-danger);
  border-radius: var(--radius-control);
  padding: 0.7rem 1rem;
  font-size: 0.9rem;
}

.hint {
  color: var(--color-text-soft);
  font-size: 0.9rem;
}

.empty-state {
  background: var(--color-surface);
  border: 1px dashed var(--color-border);
  border-radius: var(--radius-card);
  padding: 3rem 1.5rem;
  text-align: center;
}

.empty-title {
  margin: 0 0 0.25rem;
  font-size: 1.1rem;
  font-weight: 700;
}

.device-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 1.25rem;
}
</style>
