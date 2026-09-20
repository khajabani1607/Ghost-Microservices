<template>
  <div class="toast-stack">
    <transition-group name="toast">
      <div v-for="t in toasts" :key="t.id" class="toast" :class="t.type">
        <span class="toast-icon">{{ icon(t.type) }}</span>
        <div class="toast-body">
          <div class="toast-title">
            {{ t.title }}
            <span v-if="t.count > 1" class="toast-count">×{{ t.count }}</span>
          </div>
          <div v-if="t.message" class="toast-message">{{ t.message }}</div>
        </div>
        <button class="toast-close" @click="dismissToast(t.id)">✕</button>
      </div>
    </transition-group>
  </div>
</template>

<script setup>
import { toasts, dismissToast } from '../toasts.js'

function icon(type) {
  return { error: '❌', warning: '⚠️', success: '✅', info: 'ℹ️' }[type] || 'ℹ️'
}
</script>

<style scoped>
.toast-stack {
  position: fixed;
  bottom: 16px;
  right: 16px;
  display: flex;
  flex-direction: column-reverse;
  gap: 8px;
  z-index: 1000;
  max-width: 360px;
}

.toast {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  background: var(--panel);
  border: 1px solid var(--border);
  border-left: 3px solid var(--muted);
  border-radius: 10px;
  padding: 10px 10px 10px 12px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.4);
}

.toast.error { border-left-color: var(--down); }
.toast.warning { border-left-color: var(--blast); }
.toast.success { border-left-color: var(--up); }
.toast.info { border-left-color: var(--accent); }

.toast-icon {
  font-size: 16px;
}

.toast-body {
  flex: 1;
  min-width: 0;
}

.toast-title {
  font-size: 13px;
  font-weight: 600;
}

.toast-count {
  color: var(--muted);
  font-weight: 400;
  font-size: 11px;
}

.toast-message {
  font-size: 12px;
  color: var(--muted);
  margin-top: 2px;
  word-break: break-word;
}

.toast-close {
  background: transparent;
  border: none;
  color: var(--muted);
  padding: 0 2px;
  font-size: 12px;
}

.toast-enter-active,
.toast-leave-active {
  transition: all 0.2s ease;
}

.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateY(8px);
}
</style>
