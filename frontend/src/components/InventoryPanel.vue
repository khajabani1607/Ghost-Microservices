<template>
  <div class="card">
    <h3>📦 Inventory</h3>
    <p v-if="state.errors.items" class="panel-error">⚠️ Can't reach inventory-service — showing last known data.</p>

    <form class="new-row" @submit.prevent="addItem">
      <input v-model="sku" placeholder="SKU" required style="width: 90px" />
      <input v-model="name" placeholder="Name" required />
      <input v-model.number="quantity" type="number" min="0" placeholder="Qty" style="width: 64px" />
      <input v-model.number="price" type="number" step="0.01" min="0" placeholder="Price" style="width: 80px" />
      <button type="submit">Add item</button>
    </form>

    <div class="grid">
      <div v-for="item in state.items" :key="item.id" class="product-card">
        <div class="photo" :style="{ background: productIcon(item.sku).color }">
          {{ productIcon(item.sku).emoji }}
        </div>
        <div class="product-body">
          <div class="product-top">
            <strong>{{ item.name }}</strong>
            <span class="price">${{ item.price.toFixed(2) }}</span>
          </div>
          <span class="sku">{{ item.sku }}</span>

          <div class="stock-row">
            <div class="stock-bar">
              <div class="stock-fill" :class="stockLevel(item)" :style="{ width: stockPct(item) + '%' }"></div>
            </div>
            <span class="stock-count" :class="stockLevel(item)">{{ item.quantity }} left</span>
            <span v-if="deltas[item.id]" class="stock-delta" :class="deltas[item.id] > 0 ? 'pos' : 'neg'">
              {{ deltas[item.id] > 0 ? '+' : '' }}{{ deltas[item.id] }}
            </span>
          </div>

          <div class="qty-controls">
            <button @click="restock(item, -1)" :disabled="item.quantity <= 0">−</button>
            <button @click="restock(item, 1)">+</button>
            <button @click="restock(item, 10)">+10</button>
            <button class="delete" @click="remove(item.id)">Delete</button>
          </div>
        </div>
      </div>

      <p v-if="!state.items.length" class="empty">No items yet.</p>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, watch } from 'vue'
import { state, refreshItems } from '../store.js'
import { productIcon } from '../icons.js'
import * as api from '../api.js'

const sku = ref('')
const name = ref('')
const quantity = ref(0)
const price = ref(0)

// Flashes a "+10" / "-2" badge next to a stock count whenever it actually changes, so a
// live update (from someone else approving an order, restocking, chaos, etc.) is visibly
// obvious rather than just a number quietly being different next time you look.
const deltas = reactive({})
const prevQty = new Map()
const deltaTimers = new Map()

watch(
  () => state.items.map((i) => ({ id: i.id, quantity: i.quantity })),
  (items) => {
    for (const it of items) {
      if (prevQty.has(it.id)) {
        const diff = it.quantity - prevQty.get(it.id)
        if (diff !== 0) {
          deltas[it.id] = diff
          clearTimeout(deltaTimers.get(it.id))
          deltaTimers.set(
            it.id,
            setTimeout(() => delete deltas[it.id], 2500)
          )
        }
      }
      prevQty.set(it.id, it.quantity)
    }
  },
  { immediate: true }
)

const STOCK_REFERENCE = 100 // bar fills relative to a "full shelf" of ~100 units

function stockPct(item) {
  return Math.max(4, Math.min(100, Math.round((item.quantity / STOCK_REFERENCE) * 100)))
}

function stockLevel(item) {
  if (item.quantity <= 0) return 'out'
  if (item.quantity < 15) return 'low'
  return 'ok'
}

async function addItem() {
  await api.createItem({ sku: sku.value, name: name.value, quantity: quantity.value, price: price.value })
  sku.value = ''
  name.value = ''
  quantity.value = 0
  price.value = 0
  await refreshItems()
}

async function restock(item, delta) {
  await api.updateItem(item.id, { quantity: Math.max(0, item.quantity + delta) })
  await refreshItems()
}

async function remove(id) {
  await api.deleteItem(id)
  await refreshItems()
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

.new-row input[placeholder='Name'] {
  flex: 1;
  min-width: 100px;
}

.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(190px, 1fr));
  gap: 12px;
}

.product-card {
  border: 1px solid var(--border);
  border-radius: 10px;
  overflow: hidden;
  background: var(--bg);
}

.photo {
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 30px;
}

.product-body {
  padding: 10px;
}

.product-top {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 6px;
}

.price {
  color: var(--up);
  font-weight: 600;
  font-size: 12px;
}

.sku {
  color: var(--muted);
  font-size: 11px;
}

.stock-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 8px;
}

.stock-bar {
  flex: 1;
  height: 6px;
  border-radius: 999px;
  background: var(--border);
  overflow: hidden;
}

.stock-fill {
  height: 100%;
  border-radius: 999px;
  transition: width 0.3s ease;
}

.stock-fill.ok { background: var(--up); }
.stock-fill.low { background: var(--blast); }
.stock-fill.out { background: var(--down); }

.stock-count {
  font-size: 11px;
  white-space: nowrap;
}

.stock-count.ok { color: var(--up); }
.stock-count.low { color: var(--blast); }
.stock-count.out { color: var(--down); }

.stock-delta {
  font-size: 11px;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 999px;
  animation: delta-pop 2.5s ease forwards;
}

.stock-delta.pos { background: #052e16; color: var(--up); }
.stock-delta.neg { background: #450a0a; color: var(--down); }

@keyframes delta-pop {
  0% { opacity: 0; transform: translateY(2px) scale(0.9); }
  15% { opacity: 1; transform: translateY(0) scale(1.05); }
  25% { transform: scale(1); }
  80% { opacity: 1; }
  100% { opacity: 0; }
}

.qty-controls {
  display: flex;
  gap: 4px;
  margin-top: 10px;
  flex-wrap: wrap;
}

.qty-controls button {
  padding: 3px 8px;
  font-size: 11px;
}

.qty-controls .delete {
  margin-left: auto;
}

.empty {
  color: var(--muted);
  text-align: center;
  grid-column: 1 / -1;
  padding: 12px 0;
}
</style>
