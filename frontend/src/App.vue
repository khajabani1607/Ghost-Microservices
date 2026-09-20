<template>
  <div class="app">
    <header class="topbar">
      <div class="brand">
        <span class="ghost-icon">👻</span>
        <h1>Ghost</h1>
        <span class="tagline">a dead man's switch for microservices</span>
      </div>
      <div class="topbar-right">
        <span class="ws-indicator" :class="{ connected: state.wsConnected }">
          <span class="dot"></span>
          {{ state.wsConnected ? 'live' : 'reconnecting…' }}
        </span>
        <ChaosButton />
      </div>
    </header>

    <div class="stats-wrap">
      <StatsBar />
    </div>

    <main class="layout">
      <section class="col graph-col">
        <DependencyGraph :nodes="state.nodes" :edges="state.edges" :incidents="state.incidents" />
        <IncidentsFeed :incidents="state.incidents" />
      </section>

      <section class="col crud-col">
        <OrdersPanel />
        <PaymentsPanel />
        <InventoryPanel />
      </section>

      <section class="col events-col">
        <EventLog :events="state.events" />
        <FaultInjectionPanel />
      </section>
    </main>

    <ToastStack />
  </div>
</template>

<script setup>
import { onMounted, onUnmounted } from 'vue'
import { state, refreshAll, connectWebSocket } from './store.js'
import DependencyGraph from './components/DependencyGraph.vue'
import ChaosButton from './components/ChaosButton.vue'
import IncidentsFeed from './components/IncidentsFeed.vue'
import OrdersPanel from './components/OrdersPanel.vue'
import PaymentsPanel from './components/PaymentsPanel.vue'
import InventoryPanel from './components/InventoryPanel.vue'
import EventLog from './components/EventLog.vue'
import StatsBar from './components/StatsBar.vue'
import FaultInjectionPanel from './components/FaultInjectionPanel.vue'
import ToastStack from './components/ToastStack.vue'

let pollHandle = null

onMounted(() => {
  refreshAll()
  connectWebSocket()
  pollHandle = setInterval(refreshAll, 5000)
})

onUnmounted(() => {
  if (pollHandle) clearInterval(pollHandle)
})
</script>

<style scoped>
.app {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

.topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 24px;
  border-bottom: 1px solid var(--border);
  background: var(--panel);
}

.brand {
  display: flex;
  align-items: baseline;
  gap: 10px;
}

.ghost-icon {
  font-size: 22px;
}

.brand h1 {
  font-size: 20px;
  color: var(--text);
}

.tagline {
  color: var(--muted);
  font-size: 13px;
}

.topbar-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.ws-indicator {
  font-size: 12px;
  color: var(--down);
  display: flex;
  align-items: center;
  gap: 6px;
}

.ws-indicator .dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--down);
}

.ws-indicator.connected {
  color: var(--up);
}

.ws-indicator.connected .dot {
  background: var(--up);
  box-shadow: 0 0 6px var(--up);
}

.stats-wrap {
  padding: 16px 24px 0;
}

.layout {
  flex: 1;
  display: grid;
  grid-template-columns: 1.1fr 1.2fr 0.9fr;
  gap: 16px;
  padding: 16px 24px;
  align-items: start;
}

.col {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

@media (max-width: 1100px) {
  .layout {
    grid-template-columns: 1fr;
  }
}
</style>
