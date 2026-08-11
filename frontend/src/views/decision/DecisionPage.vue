<template>
  <div class="decision-page">
    <h2 style="color:var(--color-text-light);margin-bottom:16px;">📊 方案决策分析</h2>

    <div class="card-panel">
      <div class="card-title">选择订单查看决策方案</div>
      <el-select v-model="selectedOrderId" placeholder="选择已优化订单" filterable style="width:400px;" @change="loadDecisionData">
        <el-option v-for="o in optimizedOrders" :key="o.id" :label="`${o.order_no} - ${o.cargo_name}`" :value="o.id" />
      </el-select>
    </div>

    <el-row v-if="schemes.length > 0" :gutter="16">
      <el-col :span="12">
        <div class="card-panel">
          <div class="card-title">🎯 帕累托前沿 (成本 vs 时间)</div>
          <div ref="paretoChart" style="height:380px;"></div>
          <p style="color:var(--color-text-muted);font-size:12px;text-align:center;">
            帕累托前沿点 {{ paretoData.filter((p: any) => p.is_pareto).length }} 个 | 红线=最优前沿
          </p>
        </div>
      </el-col>
      <el-col :span="12">
        <div class="card-panel">
          <div class="card-title">📈 方案对比表</div>
          <el-table :data="schemes" size="small" stripe>
            <el-table-column prop="scheme_rank" label="排名" width="55" />
            <el-table-column label="运输方式" width="180">
              <template #default="{ row }">
                <el-tag v-for="(m, i) in row.mode_sequence" :key="i" size="small" :type="m === 'rail' ? '' : m === 'waterway' ? 'success' : 'warning'" style="margin:1px;">{{ m === 'rail' ? '铁路' : m === 'waterway' ? '水运' : '公路' }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="total_cost" label="总成本" width="110" sortable>
              <template #default="{ row }">¥{{ row.total_cost?.toLocaleString() }}</template>
            </el-table-column>
            <el-table-column prop="total_time_h" label="耗时(h)" width="80" sortable />
            <el-table-column prop="total_carbon_kg" label="CO₂(kg)" width="90" sortable />
          </el-table>
        </div>
      </el-col>
    </el-row>

    <el-empty v-else description="请选择已优化的订单查看决策方案" />
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, onMounted } from 'vue'
import * as echarts from 'echarts'
import { orderApi, optimApi } from '@/api'

const optimizedOrders = ref<any[]>([])
const selectedOrderId = ref<number | null>(null)
const schemes = ref<any[]>([])
const paretoData = ref<any[]>([])
const paretoChart = ref<HTMLElement>()

onMounted(async () => {
  try {
    const all: any = await orderApi.list({ status: 'optimized', page_size: 100 })
    optimizedOrders.value = Array.isArray(all) ? all : []
  } catch (e) { /* ignore */ }
})

async function loadDecisionData() {
  if (!selectedOrderId.value) return
  try {
    const results: any = await optimApi.results(selectedOrderId.value)
    schemes.value = Array.isArray(results) ? results : []

    const pareto: any = await optimApi.pareto(selectedOrderId.value)
    paretoData.value = pareto?.points || []

    await nextTick()
    renderParetoChart()
  } catch (e) { /* ignore */ }
}

function renderParetoChart() {
  if (!paretoChart.value || paretoData.value.length === 0) return
  const chart = echarts.init(paretoChart.value)

  const allPoints = paretoData.value
  const paretoPoints = allPoints.filter((p: any) => p.is_pareto).sort((a: any, b: any) => a.total_cost - b.total_cost)

  chart.setOption({
    tooltip: { trigger: 'item', formatter: (p: any) => `成本: ¥${p.value[0]?.toLocaleString()}<br/>时间: ${p.value[1]}h<br/>${p.data.is_pareto ? '✅ 帕累托最优' : ''}` },
    xAxis: { type: 'value', name: '总成本(元)', nameTextStyle: { color: '#889' }, axisLabel: { color: '#889' } },
    yAxis: { type: 'value', name: '总时间(h)', nameTextStyle: { color: '#889' }, axisLabel: { color: '#889' } },
    series: [
      {
        type: 'scatter',
        data: allPoints.filter((p: any) => !p.is_pareto).map((p: any) => ({ value: [p.total_cost, p.total_time_h], is_pareto: false })),
        itemStyle: { color: '#5a9adc', opacity: 0.5 }, symbolSize: 10,
      },
      {
        type: 'scatter',
        data: allPoints.filter((p: any) => p.is_pareto).map((p: any) => ({ value: [p.total_cost, p.total_time_h], is_pareto: true })),
        itemStyle: { color: '#f0a500' }, symbolSize: 14,
      },
      {
        type: 'line', data: paretoPoints.map((p: any) => [p.total_cost, p.total_time_h]),
        lineStyle: { color: '#f44336', type: 'dashed', width: 2 }, symbol: 'none',
      },
    ],
  })
}
</script>
