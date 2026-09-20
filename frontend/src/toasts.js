import { reactive } from 'vue'

export const toasts = reactive([])

let nextId = 1

const timers = new Map()

export function pushToast({ type = 'error', title, message, ttl = 6000 }) {
  // Dedupe identical back-to-back toasts (e.g. a 5s poll hitting the same dead service
  // repeatedly during an outage) instead of flooding the stack with copies.
  const existing = toasts.find((t) => t.title === title && t.message === message)
  if (existing) {
    existing.count += 1
    existing.ts = Date.now()
    clearTimeout(timers.get(existing.id))
    if (ttl) timers.set(existing.id, setTimeout(() => dismissToast(existing.id), ttl))
    return existing.id
  }

  const id = nextId++
  toasts.push({ id, type, title, message, count: 1, ts: Date.now() })
  if (ttl) {
    timers.set(id, setTimeout(() => dismissToast(id), ttl))
  }
  return id
}

export function dismissToast(id) {
  const idx = toasts.findIndex((t) => t.id === id)
  if (idx !== -1) toasts.splice(idx, 1)
  clearTimeout(timers.get(id))
  timers.delete(id)
}
