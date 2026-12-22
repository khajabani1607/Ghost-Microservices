<template>
  <div class="card">
    <h3>🧪 Fault injection</h3>
    <p class="hint">
      Every button below makes a real request that really fails — a real 404, a real validation
      error, or a real container stop — and the resulting failure shows up as an actual toast,
      not a canned message.
    </p>
    <div class="fault-grid">
      <button @click="trigger404" :disabled="busy">Hit missing order → 404</button>
      <button @click="triggerValidation" :disabled="busy">Submit empty order → 422</button>
      <button class="danger" @click="triggerDbOutage" :disabled="busy">Stop Postgres (10s)</button>
      <button class="danger" @click="triggerMongoOutage" :disabled="busy">Stop MongoDB (10s)</button>
      <button class="danger" @click="triggerBrokerOutage" :disabled="busy">Stop message broker (10s)</button>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import * as api from '../api.js'
import { pushToast } from '../toasts.js'

const busy = ref(false)

async function trigger404() {
  try {
    await api.fetchOrder(999999)
  } catch {
    // api.js already toasted the real 404 — nothing else to do here
  }
}

async function triggerValidation() {
  try {
    await api.createOrder({})
  } catch {
    // api.js already toasted the real 422
  }
}

async function triggerDbOutage() {
  busy.value = true
  try {
    await api.triggerInfraChaos('postgres', 10)
    pushToast({
      type: 'warning',
      title: 'Postgres stopped',
      message: 'Every service sharing it will fail real requests for ~10s, then it recovers on its own.',
      ttl: 5000,
    })
  } catch {
    // failure toast already shown
  } finally {
    setTimeout(() => (busy.value = false), 2000)
  }
}

async function triggerMongoOutage() {
  busy.value = true
  try {
    await api.triggerInfraChaos('mongo', 10)
    pushToast({
      type: 'warning',
      title: 'MongoDB stopped',
      message:
        "Orders can't be read or written for ~10s and orders-service's heartbeat check fails while it's down. Payments and inventory (on Postgres) keep working.",
      ttl: 6000,
    })
  } catch {
    // failure toast already shown
  } finally {
    setTimeout(() => (busy.value = false), 2000)
  }
}

async function triggerBrokerOutage() {
  busy.value = true
  try {
    await api.triggerInfraChaos('rabbitmq', 10)
    pushToast({
      type: 'warning',
      title: 'RabbitMQ stopped',
      message:
        'Order/payment/inventory choreography will fail for real. RabbitMQ itself takes ~30-40s to fully re-boot after restarting, so give it a bit before retrying.',
      ttl: 7000,
    })
  } catch {
    // failure toast already shown
  } finally {
    setTimeout(() => (busy.value = false), 2000)
  }
}
</script>

<style scoped>
.card {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 16px;
}

.hint {
  color: var(--muted);
  font-size: 11px;
  margin: -4px 0 12px 0;
}

.fault-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.fault-grid button {
  padding: 8px;
  font-size: 12px;
}

.fault-grid button.danger {
  background: #450a0a;
  border-color: var(--down);
  color: #fca5a5;
}

.fault-grid button.danger:hover:not(:disabled) {
  background: #611414;
}
</style>
