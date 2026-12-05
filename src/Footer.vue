<template>
  <footer class="footer">
    <span>Total Page View <b id="busuanzi_site_pv">—</b></span>
    <span class="sep">·</span>
    <span>Total Visits <b id="busuanzi_today_pv">—</b></span>
    <span class="sep">·</span>
    <span>Site Total Visitors <b id="busuanzi_site_uv">—</b></span>
  </footer>
</template>

<style scoped>
.footer {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-wrap: wrap;
  gap: 6px;
  padding: 24px 16px 32px;
  font-size: 13px;
  color: #6b7280;
}

.footer b {
  color: #111827;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.sep {
  color: #d1d5db;
}
</style>