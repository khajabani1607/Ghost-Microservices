<template>
  <div class="card" :class="{ 'needs-action': pending.length }">
    <h3>
      💳 Payments
      <span v-if="pending.length" class="pending-badge">{{ pending.length }} awaiting approval</span>
    </h3>
    <p v-if="state.errors.payments" class="panel-error">⚠️ Can't reach payment-service — showing last known data.</p>

    <div class="list">
      <div
        v-for="p in sortedPayments"
        :key="p.id"
        class="payment-row"
        :class="{ 'is-pending': p.status === 'pending_approval' }"
      >
        <span class="status-icon">{{ statusIcon(p.status) }}</span>
        <div class="payment-body">
          <div class="payment-top">
            <strong>${{ p.amount.toFixed(2) }}</strong>
            <span class="badge" :class="p.status">{{ p.status.replace('_', ' ') }}</span>
          </div>
          <div class="payment-meta">
            for order <span class="order-ref">#{{ p.order_id }}</span> · {{ p.method }} ·
            {{ new Date(p.created_at).toLocaleTimeString() }}
          </div>
        </div>
        <div class="actions">
          <template v-if="p.status === 'pending_approval'">
            <button class="approve" @click="approve(p.id)">✓ Approve</button>
            <button class="reject" @click="reject(p.id)">✕ Reject</button>
          </template>
          <template v-else>
            <button v-if="p.status === 'succeeded'" @click="refund(p.id)">Refund</button>
            <button @click="remove(p.id)">Delete</button>
          </template>
        </div>
      </div>
      <p v-if="!state.payments.length" class="empty">No payments yet.</p>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { state, refreshPayments } from '../store.js'
import * as api from '../api.js'

const pending = computed(() => state.payments.filter((p) => p.status === 'pending_approval'))

// pending-approval payments float to the top so the action you need to take is the first thing you see
const sortedPayments = computed(() =>
  [...state.payments].sort((a, b) => {
    const aPending = a.status === 'pending_approval' ? 0 : 1
    const bPending = b.status === 'pending_approval' ? 0 : 1
    return aPending - bPending
  })
)

function statusIcon(status) {
  return { pending_approval: '🕐', succeeded: '✅', failed: '❌', refunded: '↩️' }[status] || '•'
}

async function approve(id) {
  await api.approvePayment(id)
  await refreshPayments()
}

async function reject(id) {
  await api.rejectPayment(id)
  await refreshPayments()
}

async function refund(id) {
  await api.refundPayment(id)
  await refreshPayments()
}

async function remove(id) {
  await api.deletePayment(id)
  await refreshPayments()
}
</script>

<style scoped>
.card {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 16px;
}

.card.needs-action {
  border-color: var(--blast);
  box-shadow: 0 0 0 1px rgba(245, 158, 11, 0.25);
}

h3 {
  display: flex;
  align-items: center;
  gap: 8px;
}

.pending-badge {
  background: #422006;
  color: var(--blast);
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 999px;
  font-weight: 600;
}

.list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 340px;
  overflow-y: auto;
}

.payment-row {
  display: flex;
  align-items: center;
  gap: 10px;
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 8px 10px;
  background: var(--bg);
}

.payment-row.is-pending {
  border-color: var(--blast);
  background: rgba(245, 158, 11, 0.06);
}

.status-icon {
  font-size: 18px;
}

.payment-body {
  flex: 1;
  min-width: 0;
}

.payment-top {
  display: flex;
  align-items: center;
  gap: 8px;
}

.payment-meta {
  font-size: 11px;
  color: var(--muted);
  margin-top: 2px;
}

.order-ref {
  color: var(--accent);
}

.actions {
  display: flex;
  gap: 6px;
  flex-shrink: 0;
}

.actions .approve {
  background: #052e16;
  border-color: var(--up);
  color: var(--up);
}

.actions .approve:hover {
  background: #064e24;
}

.actions .reject {
  background: #450a0a;
  border-color: var(--down);
  color: var(--down);
}

.actions .reject:hover {
  background: #611414;
}

.empty {
  color: var(--muted);
  text-align: center;
  padding: 12px 0;
}
</style>
