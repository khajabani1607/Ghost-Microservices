<template>
  <div class="card">
    <h3>Live event stream</h3>
    <p class="hint">RabbitMQ choreography (order/payment/inventory) + Ghost telemetry, relayed over one WebSocket</p>
    <div class="log">
      <div v-for="(evt, i) in events" :key="i" class="row" :class="evt.channel">
        <span class="evt-icon">{{ eventIcon(evt.routing_key || evt.event) }}</span>
        <span class="rk">{{ evt.routing_key || evt.event || '' }}</span>
        <span class="body">{{ summarize(evt) }}</span>
        <span class="time">{{ new Date(evt.receivedAt).toLocaleTimeString() }}</span>
      </div>
      <p v-if="!events.length" class="empty">Waiting for events…</p>
    </div>
  </div>
</template>

<script setup>
import { eventIcon } from '../icons.js'

defineProps({ events: { type: Array, default: () => [] } })

function summarize(evt) {
  const { channel, routing_key, receivedAt, event, ...rest } = evt
  return Object.entries(rest)
    .map(([k, v]) => `${k}=${JSON.stringify(v)}`)
    .join(' ')
}
</script>

<style scoped>
.card {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 16px;
  height: 100%;
  display: flex;
  flex-direction: column;
}

.hint {
  color: var(--muted);
  font-size: 11px;
  margin: -4px 0 10px 0;
}

.log {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-family: 'Cascadia Code', 'Consolas', monospace;
  font-size: 11px;
  max-height: 640px;
}

.row {
  display: grid;
  grid-template-columns: 22px 160px 1fr 70px;
  align-items: center;
  gap: 8px;
  padding: 4px 6px;
  border-radius: 4px;
  border-left: 3px solid var(--border);
  white-space: nowrap;
  overflow: hidden;
}

.row.domain { border-left-color: var(--accent); }
.row.ghost { border-left-color: var(--blast); }

.evt-icon {
  font-size: 13px;
  text-align: center;
}

.rk {
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
}

.body {
  color: var(--muted);
  overflow: hidden;
  text-overflow: ellipsis;
}

.time {
  color: var(--muted);
  text-align: right;
}

.empty {
  color: var(--muted);
  font-size: 13px;
}
</style>
