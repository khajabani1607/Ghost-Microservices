// Deterministic per-SKU "product photo": no external image hosting to depend on, but every
// item still gets a distinct, consistent icon + color instead of a bare text row.
const EMOJIS = ['📦', '🧩', '⚙️', '🎁', '🧰', '🔧', '💡', '🧲', '🪀', '🧶', '🧵', '🪛']
const COLORS = ['#8b5cf6', '#22c55e', '#f59e0b', '#3b82f6', '#ec4899', '#14b8a6', '#f43f5e', '#a3e635']

function hashCode(str) {
  let h = 0
  for (let i = 0; i < str.length; i++) {
    h = (h * 31 + str.charCodeAt(i)) | 0
  }
  return Math.abs(h)
}

export function productIcon(key) {
  const h = hashCode(key || '?')
  return {
    emoji: EMOJIS[h % EMOJIS.length],
    color: COLORS[h % COLORS.length],
  }
}

const EVENT_ICONS = {
  'order.created': '🛒',
  'order.payment_confirmed': '💳',
  'order.updated': '🔄',
  'order.cancelled': '🚫',
  'payment.processed': '✅',
  'payment.failed': '❌',
  'payment.refund_requested': '↩️',
  'payment.refunded': '💸',
  'inventory.reserved': '📉',
  'inventory.out_of_stock': '⚠️',
}

export function eventIcon(routingKeyOrEvent) {
  return EVENT_ICONS[routingKeyOrEvent] || (routingKeyOrEvent?.startsWith('latency') ? '⏱️' : '👻')
}
