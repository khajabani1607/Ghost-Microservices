<template>
  <div class="card">
    <h3>🛒 Orders</h3>
    <p v-if="state.errors.orders" class="panel-error">⚠️ Can't reach orders-service — showing last known data.</p>

    <form class="new-row" @submit.prevent="submitOrder">
      <input v-model="customerName" placeholder="Customer name" required />
      <select v-model="selectedSku">
        <option v-for="item in state.items" :key="item.sku" :value="item.sku" :disabled="item.quantity <= 0">
          {{ item.name }} (${{ item.price.toFixed(2) }}) — {{ item.quantity <= 0 ? 'out of stock' : `${item.quantity} left` }}
        </option>
      </select>
      <input v-model.number="qty" type="number" min="1" :max="maxQty" style="width: 56px" @input="clampQty" />
      <span class="stock-hint">/ {{ maxQty }} in stock</span>
      <button type="submit" :disabled="maxQty < 1">Place order</button>
    </form>

    <div class="orders-list">
      <div v-for="o in state.orders" :key="o.id" class="order-card">
        <div class="order-top">
          <div class="order-id">
            <span class="hash">#{{ o.id }}</span>
            <strong>{{ o.customer_name }}</strong>
          </div>
          <div class="order-total">${{ o.total_amount.toFixed(2) }}</div>
        </div>

        <div class="items-row">
          <span v-for="(it, idx) in o.items" :key="idx" class="item-chip">
            <span class="chip-icon" :style="{ background: productIcon(it.sku).color }">{{
              productIcon(it.sku).emoji
            }}</span>
            {{ it.name }} × {{ it.qty }}
          </span>
        </div>

        <OrderStepper :order="o" />

        <div class="order-bottom">
          <span class="badge" :class="o.status">{{ o.status.replace('_', ' ') }}</span>
          <span class="timestamp">{{ new Date(o.created_at).toLocaleTimeString() }}</span>
          <div class="actions">
            <button v-if="o.status === 'pending'" @click="cancel(o.id)">Cancel</button>
            <button @click="remove(o.id)">Delete</button>
          </div>
        </div>
      </div>

      <p v-if="!state.orders.length" class="empty">No orders yet — place one above.</p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { state, refreshOrders, refreshItems } from '../store.js'
import { productIcon } from '../icons.js'
import * as api from '../api.js'
import OrderStepper from './OrderStepper.vue'

const customerName = ref('')
const selectedSku = ref('')
const qty = ref(1)

refreshItems()

// You can never order more than what's actually on the shelf — the input is hard-capped to
// the selected item's current stock, so the UI itself prevents the over-ordering case
// (backend still rejects it too, as a safety net for concurrent orders racing the same stock).
const selectedItem = computed(() => state.items.find((i) => i.sku === selectedSku.value))
const maxQty = computed(() => (selectedItem.value ? selectedItem.value.quantity : 0))

watch(
  () => state.items,
  (items) => {
    if (items.length && (!selectedSku.value || !items.some((i) => i.sku === selectedSku.value))) {
      const firstInStock = items.find((i) => i.quantity > 0)
      selectedSku.value = firstInStock ? firstInStock.sku : items[0].sku
    }
  },
  { immediate: true }
)

watch(maxQty, (max) => {
  if (qty.value > max) qty.value = Math.max(1, max)
})

function clampQty() {
  if (qty.value > maxQty.value) qty.value = maxQty.value
  if (qty.value < 1) qty.value = 1
}

async function submitOrder() {
  const item = selectedItem.value
  if (!item || maxQty.value < 1) return
  clampQty()
  await api.createOrder({
    customer_name: customerName.value,
    items: [{ sku: item.sku, name: item.name, qty: qty.value, price: item.price }],
  })
  customerName.value = ''
  qty.value = 1
  await refreshOrders()
}

async function cancel(id) {
  await api.cancelOrder(id)
  await refreshOrders()
}

async function remove(id) {
  await api.deleteOrder(id)
  await refreshOrders()
}
</script>

<style scoped>
.card {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 16px;
}

.new-row {
  display: flex;
  gap: 8px;
  margin-bottom: 14px;
  flex-wrap: wrap;
}

.new-row input[placeholder='Customer name'] {
  flex: 1;
  min-width: 120px;
}

.stock-hint {
  font-size: 11px;
  color: var(--muted);
  align-self: center;
}

.orders-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 560px;
  overflow-y: auto;
}

.order-card {
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 12px;
  background: var(--bg);
}

.order-top {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 6px;
}

.order-id {
  display: flex;
  gap: 6px;
  align-items: baseline;
}

.hash {
  color: var(--muted);
  font-size: 12px;
}

.order-total {
  font-weight: 700;
  color: var(--up);
}

.items-row {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  margin-bottom: 10px;
}

.item-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 3px 10px 3px 3px;
  font-size: 12px;
}

.chip-icon {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
}

.order-bottom {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 10px;
}

.timestamp {
  color: var(--muted);
  font-size: 11px;
  flex: 1;
}

.actions {
  display: flex;
  gap: 6px;
}

.empty {
  color: var(--muted);
  text-align: center;
  padding: 12px 0;
}
</style>
