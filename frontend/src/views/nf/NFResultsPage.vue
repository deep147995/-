<template>
  <div class="nf-results-page">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
      <h2 style="color:var(--color-text-light);">📊 有色路径优化结果</h2>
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
          <el-tag size="small" effect="dark">{{ r.total_time_h.toFixed(1) }}h</el-tag>
          <el-tag size="small" effect="dark" type="success">{{ r.total_carbon_kg.toFixed(0) }}kg CO₂</el-tag>
          <el-tag size="small" effect="dark" type="info">{{ r.total_distance_km.toFixed(0) }}km</el-tag>
        </div>

        <!-- 五分量成本明细 -->
        <div style="margin-top:12px;display:flex;gap:16px;flex-wrap:wrap;">
          <div style="text-align:center;padding:8px;background:var(--color-bg-sidebar);border-radius:6px;min-width:80px;">
            <div style="color:var(--color-text-muted);font-size:11px;">运输</div>
            <div style="color:var(--color-text-light);font-weight:600;">¥{{ r.transport_cost.toFixed(0) }}</div>
          </div>
          <div style="text-align:center;padding:8px;background:var(--color-bg-sidebar);border-radius:6px;min-width:80px;">
            <div style="color:var(--color-text-muted);font-size:11px;">换装</div>
            <div style="color:var(--color-text-light);font-weight:600;">¥{{ r.transship_cost.toFixed(0) }}</div>
          </div>
          <div style="text-align:center;padding:8px;background:var(--color-bg-sidebar);border-radius:6px;min-width:80px;">
            <div style="color:var(--color-text-muted);font-size:11px;">时间</div>
            <div style="color:var(--color-text-light);font-weight:600;">¥{{ (r.time_cost || 0).toFixed(0) }}</div>
          </div>
          <div style="text-align:center;padding:8px;background:var(--color-bg-sidebar);border-radius:6px;min-width:80px;">
            <div style="color:var(--color-text-muted);font-size:11px;">货损</div>
            <div style="color:var(--color-text-light);font-weight:600;">¥{{ (r.damage_cost || 0).toFixed(0) }}</div>
          </div>
          <div style="text-align:center;padding:8px;background:var(--color-bg-sidebar);border-radius:6px;min-width:80px;">
            <div style="color:var(--color-text-muted);font-size:11px;">惩罚</div>
            <div style="color:var(--color-danger);font-weight:600;">¥{{ (r.penalty_cost || 0).toFixed(0) }}</div>
          </div>
        </div>

        <!-- 路径可视化 -->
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
import { nfOrderApi, nfOptimApi } from '@/api'

const route = useRoute()
const selectedOrderId = ref<number | null>(null)
const optimizedOrders = ref<any[]>([])
const results = ref<any[]>([])

function modeLabel(m: string) { return { road: '公路', rail: '铁路', waterway: '水运' }[m] || m }
function modeColor(m: string) { return { road: '#f0a500', rail: '#3a7abc', waterway: '#00c853' }[m] || '#8899aa' }

onMounted(async () => {
  try {
    const res: any = await nfOrderApi.list({ status: 'optimized', page_size: 100 })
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
  try { results.value = (await nfOptimApi.results(id)) as any || [] } catch (e) { results.value = [] }
}
</script>

<style scoped>
.number-highlight { font-size: 28px; font-weight: 700; color: var(--color-accent); font-family: 'DIN', 'Monaco', monospace; }
</style>
