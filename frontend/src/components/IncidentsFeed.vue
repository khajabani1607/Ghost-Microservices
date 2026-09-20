<template>
  <div class="card">
    <h3>Incidents</h3>
    <ul v-if="incidents.length" class="list">
      <li v-for="inc in incidents" :key="inc.id" class="row">
        <div class="row-top">
          <strong>{{ inc.service_name }}</strong>
          <span class="badge" :class="inc.status">{{ inc.status }}</span>
        </div>
        <div class="kind">{{ inc.kind.replace('_', ' ') }} — {{ inc.detail }}</div>
        <div v-if="inc.blast_radius && inc.blast_radius.length" class="blast">
          blast radius: {{ inc.blast_radius.join(', ') }}
        </div>
        <div class="time">{{ new Date(inc.started_at).toLocaleTimeString() }}</div>
      </li>
    </ul>
    <p v-else class="empty">No incidents. All quiet.</p>
  </div>
</template>

<script setup>
defineProps({ incidents: { type: Array, default: () => [] } })
</script>

<style scoped>
.card {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 16px;
  max-height: 260px;
  overflow-y: auto;
}

.list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.row {
  border-bottom: 1px solid var(--border);
  padding-bottom: 8px;
  font-size: 13px;
}

.row-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.kind {
  color: var(--muted);
  font-size: 12px;
  margin-top: 2px;
}

.blast {
  color: var(--blast);
  font-size: 12px;
  margin-top: 2px;
}

.time {
  color: var(--muted);
  font-size: 11px;
  margin-top: 2px;
}

.empty {
  color: var(--muted);
  font-size: 13px;
}
</style>
