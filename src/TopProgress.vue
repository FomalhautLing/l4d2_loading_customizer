<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  active: boolean
  progress: number
}>()

// 避免 NaN / 负数 / 超过 100
const width = computed(() => {
  const p = props.progress
  if (!Number.isFinite(p)) return 0
  return Math.min(100, Math.max(0, p))
})
</script>

<template>
  <Teleport to="body">
    <div
        class="top-progress"
        :class="{ active }"
        :style="{ '--p': `${width}%` }"
        aria-hidden="true"
    >
      <div class="bar" />
      <div class="glow" />
    </div>
  </Teleport>
</template>

<style scoped>
.top-progress {
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 5px;
  z-index: 2147483647; /* 高于 Element Plus 所有浮层 */
  pointer-events: none;
  opacity: 1;
  transition: opacity 0.2s ease;
}
.top-progress.active {
  opacity: 1;
}

.bar {
  height: 100%;
  width: var(--p, 0%);
  background: linear-gradient(90deg, #2563eb, #60a5fa);
  box-shadow: 0 1px 4px rgba(37, 99, 235, 0.5);
  transition: width 0.25s ease;
  border-radius: 0 2px 2px 0;
}

.glow {
  position: fixed;
  top: 0;
  left: var(--p, 0%);
  transform: translateX(-100%);
  width: 80px;
  height: 4px;
  background: linear-gradient(90deg, transparent, rgba(147, 197, 253, 0.95));
  transition: left 0.25s ease;
  filter: blur(1px);
}

/* 页面顶部被浏览器地址栏遮挡时仍可见（移动端） */
@media (max-width: 768px) {
  .top-progress { height: 3px; }
  .glow { height: 3px; }
}
</style>