<template>
  <div class="stats-bar">
    <div class="tile">
      <span class="tile-icon">🛒</span>
      <div>
        <div class="tile-value">{{ state.orders.length }}</div>
        <div class="tile-label">Orders</div>
      </div>
    </div>
    <div class="tile">
      <span class="tile-icon">⏳</span>
      <div>
        <div class="tile-value">{{ inProgress }}</div>
        <div class="tile-label">In progress</div>
      </div>
    </div>
    <div class="tile">
      <span class="tile-icon">💰</span>
      <div>
        <div class="tile-value">${{ revenue.toFixed(2) }}</div>
        <div class="tile-label">Revenue collected</div>
      </div>
    </div>
    <div class="tile">
      <span class="tile-icon">📦</span>
      <div>
        <div class="tile-value">{{ stockTotal }}</div>
        <div class="tile-label">Units in stock</div>
      </div>
    </div>
    <div class="tile" :class="{ alert: openIncidents > 0 }">
      <span class="tile-icon">{{ openIncidents > 0 ? '🔥' : '🛡️' }}</span>
      <div>
        <div class="tile-value">{{ openIncidents }}</div>
        <div class="tile-label">Open incidents</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { state } from '../store.js'

const inProgress = computed(
  () => state.orders.filter((o) => o.status === 'pending' || o.status === 'payment_confirmed').length
)
const revenue = computed(() =>
  state.payments.filter((p) => p.status === 'succeeded').reduce((sum, p) => sum + p.amount, 0)
)
const stockTotal = computed(() => state.items.reduce((sum, i) => sum + i.quantity, 0))
const openIncidents = computed(() => state.incidents.filter((i) => i.status === 'open').length)
</script>

<style scoped>
.stats-bar {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 12px;
}

.tile {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 12px 14px;
  display: flex;
  align-items: center;
  gap: 10px;
}

.tile.alert {
  border-color: var(--down);
  box-shadow: 0 0 0 1px rgba(239, 68, 68, 0.2);
}

.tile-icon {
  font-size: 22px;
}

.tile-value {
  font-size: 18px;
  font-weight: 700;
  line-height: 1.1;
}

.tile-label {
  font-size: 11px;
  color: var(--muted);
  margin-top: 2px;
}

@media (max-width: 900px) {
  .stats-bar {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
