import { reactive } from 'vue'
import * as api from './api.js'
import { pushToast } from './toasts.js'

export const state = reactive({
  nodes: [],
  edges: [],
  incidents: [],
  orders: [],
  payments: [],
  items: [],
  events: [],
  wsConnected: false,
  // Per-panel fetch health — lets a panel show "can't reach this service" instead of just
  // silently keeping stale data when its backend is down (e.g. mid fault-injection).
  errors: { graph: false, incidents: false, orders: false, payments: false, items: false },
})

let ws = null
let everConnected = false

// api.js already toasts the underlying HTTP/network failure; these wrappers just make sure a
// failed refresh never throws into a caller (so unrelated UI actions don't break) and instead
// flips a per-resource flag the panels can render around.
async function safeRefresh(key, fn) {
  try {
    await fn()
    state.errors[key] = false
  } catch {
    state.errors[key] = true
  }
}

export const refreshGraph = () =>
  safeRefresh('graph', async () => {
    const data = await api.fetchGraph()
    state.nodes = data.nodes
    state.edges = data.edges
  })

export const refreshIncidents = () =>
  safeRefresh('incidents', async () => {
    state.incidents = await api.fetchIncidents()
  })

export const refreshOrders = () =>
  safeRefresh('orders', async () => {
    state.orders = await api.fetchOrders()
  })

export const refreshPayments = () =>
  safeRefresh('payments', async () => {
    state.payments = await api.fetchPayments()
  })

export const refreshItems = () =>
  safeRefresh('items', async () => {
    state.items = await api.fetchItems()
  })

export async function refreshAll() {
  await Promise.allSettled([refreshGraph(), refreshIncidents(), refreshOrders(), refreshPayments(), refreshItems()])
}

function pushEvent(evt) {
  state.events.unshift({ ...evt, receivedAt: new Date().toISOString() })
  if (state.events.length > 80) state.events.length = 80
}

export function connectWebSocket() {
  ws = new WebSocket(api.wsUrl())

  ws.onopen = () => {
    state.wsConnected = true
    if (everConnected) {
      pushToast({ type: 'success', title: 'Reconnected', message: 'Live updates resumed.', ttl: 3000 })
    }
    everConnected = true
  }
  ws.onclose = () => {
    if (state.wsConnected) {
      pushToast({
        type: 'warning',
        title: 'Lost connection to Ghost',
        message: 'The live event stream dropped — reconnecting…',
        ttl: 4000,
      })
    }
    state.wsConnected = false
    setTimeout(connectWebSocket, 2000)
  }
  ws.onerror = () => ws.close()

  ws.onmessage = (event) => {
    let msg
    try {
      msg = JSON.parse(event.data)
    } catch {
      return
    }
    pushEvent(msg)

    if (msg.channel === 'ghost') {
      refreshGraph()
      refreshIncidents()
    } else if (msg.channel === 'domain') {
      const rk = msg.routing_key || ''
      if (rk.startsWith('order.')) refreshOrders()
      if (rk.startsWith('payment.')) refreshPayments()
      if (rk.startsWith('inventory.')) refreshItems()
    }
  }
}
