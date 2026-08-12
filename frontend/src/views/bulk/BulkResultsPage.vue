<template>
  <div class="bulk-results-page">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
      <h2 style="color:var(--color-text-light);">📊 大宗换装优化结果</h2>
      <el-select v-model="selectedOrderId" placeholder="选择订单查看结果" filterable style="width:300px;" @change="loadResults">
        <el-option v-for="o in optimizedOrders" :key="o.id" :label="`${o.order_no} - ${o.cargo_name}`" :value="o.id" />
      </el-select>
    </div>

    <el-empty v-if="!selectedOrderId" description="请选择一个已优化的订单查看结果" />

    <div v-if="results.length > 0">
      <div class="card-panel" v-for="r in results" :key="r.id" style="margin-bottom:16px;">
        <div style="display:flex;align-items:center;gap:16px;flex-wrap:wrap;">
          <el-tag type="warning" size="large">方案 {{ r.scheme_rank }}</el-tag>
          <span class="number-highlight">¥{{ r.total_cost.toFixed(0) }}</span>
          <el-tag size="small" effect="dark">换装{{ r.transship_count }}次</el-tag>
          <el-tag size="small" effect="dark">{{ r.total_time_h.toFixed(1) }}h</el-tag>
          <el-tag size="small" effect="dark" type="success">{{ r.total_carbon_kg.toFixed(0) }}kg CO₂</el-tag>
        </div>

        <!-- 成本明细 -->
        <div style="margin-top:12px;display:flex;gap:24px;">
          <div>
            <span style="color:var(--color-text-muted);font-size:12px;">运输成本</span>
            <div style="color:var(--color-text-light);font-weight:600;">¥{{ r.transport_cost.toFixed(0) }}</div>
          </div>
          <div>
            <span style="color:var(--color-text-muted);font-size:12px;">换装成本</span>
            <div style="color:var(--color-text-light);font-weight:600;">¥{{ r.transship_cost.toFixed(0) }}</div>
          </div>
          <div>
            <span style="color:var(--color-text-muted);font-size:12px;">总距离</span>
            <div style="color:var(--color-text-light);font-weight:600;">{{ r.total_distance_km.toFixed(0) }} km</div>
          </div>
        </div>

        <!-- 路径 -->
        <div style="margin-top:12px;display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
          <template v-for="(nodeId, idx) in r.route_sequence" :key="idx">
            <el-tag type="info" size="small">N{{ String(nodeId).padStart(2, '0') }}</el-tag>
            <span v-if="idx < r.mode_sequence.length" :style="{color: modeColor(r.mode_sequence[idx]), fontSize:'12px'}">
              —{{ modeLabel(r.mode_sequence[idx]) }}→
            </span>
          </template>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { bulkOrderApi, bulkOptimApi } from '@/api'

const route = useRoute()
const selectedOrderId = ref<number | null>(null)
const optimizedOrders = ref<any[]>([])
const results = ref<any[]>([])

function modeLabel(m: string) { return { road: '公路', rail: '铁路', waterway: '水运' }[m] || m }
function modeColor(m: string) { return { road: '#f0a500', rail: '#3a7abc', waterway: '#00c853' }[m] || '#8899aa' }

onMounted(async () => {
  try {
    const res: any = await bulkOrderApi.list({ status: 'optimized', page_size: 100 })
    optimizedOrders.value = Array.isArray(res) ? res : []
  } catch (e) { /* ignore */ }
  const orderId = route.query.orderId
  if (orderId) {
    selectedOrderId.value = Number(orderId)
    await loadResults(Number(orderId))
  }
})

async function loadResults(oid?: number) {
  const id = oid || selectedOrderId.value
  if (!id) return
  try { results.value = (await bulkOptimApi.results(id)) as any || [] } catch (e) { results.value = [] }
}
</script>

<style scoped>
.number-highlight { font-size: 28px; font-weight: 700; color: var(--color-accent); font-family: 'DIN', 'Monaco', monospace; }
</style>
