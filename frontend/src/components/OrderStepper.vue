<template>
  <div class="stepper">
    <div v-for="(step, i) in steps" :key="step.label" class="step-wrap">
      <div class="node-row">
        <div class="step" :class="step.state" :title="step.hint">
          <span v-if="step.state === 'done'">✓</span>
          <span v-else-if="step.state === 'failed'">✕</span>
          <span v-else-if="step.state === 'refunded'">↺</span>
          <span v-else>{{ i + 1 }}</span>
        </div>
        <div v-if="i < steps.length - 1" class="connector" :class="{ done: step.state === 'done' }"></div>
      </div>
      <span class="label" :class="step.state">{{ step.label }}</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ order: { type: Object, required: true } })

const steps = computed(() => {
  const o = props.order
  const paymentState =
    o.payment_status === 'ok'
      ? 'done'
      : o.payment_status === 'failed'
        ? 'failed'
        : o.payment_status === 'refunded'
          ? 'refunded'
          : 'pending'

  const inventoryState =
    o.inventory_status === 'ok' ? 'done' : o.inventory_status === 'failed' ? 'failed' : 'pending'

  const confirmedState = o.status === 'confirmed' ? 'done' : o.status === 'cancelled' ? 'failed' : 'pending'

  return [
    { label: 'Placed', state: 'done', hint: 'Order received' },
    { label: 'Payment', state: paymentState, hint: `Payment: ${o.payment_status}` },
    { label: 'Inventory', state: inventoryState, hint: `Inventory: ${o.inventory_status}` },
    { label: 'Confirmed', state: confirmedState, hint: `Order: ${o.status}` },
  ]
})
</script>

<style scoped>
.stepper {
  display: flex;
  width: 100%;
}

.step-wrap {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.node-row {
  display: flex;
  align-items: center;
  width: 100%;
}

.step {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 700;
  flex-shrink: 0;
  border: 2px solid var(--border);
  background: var(--bg);
  color: var(--muted);
  z-index: 1;
}

.step.done {
  background: var(--up);
  border-color: var(--up);
  color: #04140a;
}

.step.failed {
  background: var(--down);
  border-color: var(--down);
  color: #fff;
}

.step.refunded {
  background: var(--accent);
  border-color: var(--accent);
  color: #fff;
}

.connector {
  flex: 1;
  height: 2px;
  background: var(--border);
  margin: 0 2px;
}

.connector.done {
  background: var(--up);
}

.label {
  font-size: 10px;
  color: var(--muted);
  margin-top: 4px;
  text-align: center;
}

.label.done { color: var(--up); }
.label.failed { color: var(--down); }
.label.refunded { color: var(--accent); }
</style>
