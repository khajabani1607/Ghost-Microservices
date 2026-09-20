<template>
  <button class="chaos-btn" :disabled="loading" @click="onClick" title="Stops a random service's container">
    {{ loading ? 'summoning chaos…' : '💀 Chaos' }}
  </button>
</template>

<script setup>
import { ref } from 'vue'
import { triggerChaos } from '../api.js'

const loading = ref(false)

async function onClick() {
  loading.value = true
  try {
    await triggerChaos()
  } catch (e) {
    console.error('chaos failed', e)
  } finally {
    setTimeout(() => {
      loading.value = false
    }, 1500)
  }
}
</script>

<style scoped>
.chaos-btn {
  background: #7f1d1d;
  color: #fecaca;
  border: 1px solid #ef4444;
  padding: 8px 16px;
  border-radius: 8px;
  font-weight: 600;
  font-size: 13px;
}

.chaos-btn:hover:not(:disabled) {
  background: #991b1b;
}
</style>
