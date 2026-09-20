import { pushToast } from './toasts.js'

const GHOST = '/api/ghost'
const ORDERS = '/api/orders'
const PAYMENTS = '/api/payments'
const INVENTORY = '/api/inventory'

async function extractDetail(res) {
  try {
    const body = await res.clone().json()
    if (body && body.detail) return typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)
  } catch {
    // response wasn't JSON — fall through to statusText
  }
  return res.statusText || `HTTP ${res.status}`
}

// Every request funnels through here, so a real failure — a real 404, a real 500 from a
// database that's actually down, a connection that actually refused — always surfaces as a
// toast. Nothing about the failure text is invented; it's whatever the server (or the
// network) actually said.
async function request(url, options) {
  let res
  try {
    res = await fetch(url, options)
  } catch (err) {
    pushToast({ type: 'error', title: 'Network error', message: `${url}: ${err.message}` })
    throw err
  }

  if (!res.ok) {
    const detail = await extractDetail(res)
    pushToast({ type: 'error', title: `${res.status} ${res.statusText}`, message: `${url}\n${detail}` })
    throw new Error(`${res.status}: ${detail}`)
  }

  if (res.status === 204) return null
  try {
    return await res.json()
  } catch {
    return null
  }
}

const get = (url) => request(url)
const post = (url, body) =>
  request(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) })
const patch = (url, body) =>
  request(url, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
const del = (url) => request(url, { method: 'DELETE' })

// Ghost core
export const fetchGraph = () => get(`${GHOST}/services/graph`)
export const fetchIncidents = () => get(`${GHOST}/incidents`)
export const triggerChaos = () => post(`${GHOST}/chaos`)
export const triggerInfraChaos = (target, seconds) => post(`${GHOST}/chaos/infra?target=${target}&seconds=${seconds}`)

// Orders
export const fetchOrders = () => get(`${ORDERS}/orders`)
export const fetchOrder = (id) => get(`${ORDERS}/orders/${id}`)
export const createOrder = (payload) => post(`${ORDERS}/orders`, payload)
export const cancelOrder = (id) => post(`${ORDERS}/orders/${id}/cancel`)
export const deleteOrder = (id) => del(`${ORDERS}/orders/${id}`)

// Payments
export const fetchPayments = () => get(`${PAYMENTS}/payments`)
export const updatePayment = (id, payload) => patch(`${PAYMENTS}/payments/${id}`, payload)
export const deletePayment = (id) => del(`${PAYMENTS}/payments/${id}`)
export const approvePayment = (id) => post(`${PAYMENTS}/payments/${id}/approve`)
export const rejectPayment = (id) => post(`${PAYMENTS}/payments/${id}/reject`)
export const refundPayment = (id) => post(`${PAYMENTS}/payments/${id}/refund`)

// Inventory
export const fetchItems = () => get(`${INVENTORY}/items`)
export const createItem = (payload) => post(`${INVENTORY}/items`, payload)
export const updateItem = (id, payload) => patch(`${INVENTORY}/items/${id}`, payload)
export const deleteItem = (id) => del(`${INVENTORY}/items/${id}`)

export function wsUrl() {
  const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
  return `${proto}://${window.location.host}/ws`
}
