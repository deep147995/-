<template>
  <div class="emission-page">
    <h2 style="color:var(--color-text-light);margin-bottom:16px;">🌿 环保与合规追踪</h2>

    <div class="card-panel">
      <div class="card-title">选择优化方案</div>
      <el-select v-model="selectedResultId" placeholder="选择已优化结果" filterable style="width:400px;" @change="loadEmissionData">
        <el-option v-for="r in allResults" :key="r.id" :label="`订单#${r.order_id} - 方案${r.scheme_rank} (¥${r.total_cost})`" :value="r.id" />
      </el-select>
    </div>

    <el-row v-if="carbonData" :gutter="16">
      <el-col :span="12">
        <div class="card-panel">
          <div class="card-title">🏭 碳排放分析</div>
          <div ref="carbonChart" style="height:300px;"></div>
          <el-descriptions :column="2" border size="small" style="margin-top:12px;">
            <el-descriptions-item label="方案碳排放">{{ carbonData.total_carbon_kg?.toLocaleString() }} kg</el-descriptions-item>
            <el-descriptions-item label="纯公路等效">{{ carbonData.road_equivalent_carbon_kg?.toLocaleString() }} kg</el-descriptions-item>
            <el-descriptions-item label="减排量">{{ carbonData.carbon_saved_kg?.toLocaleString() }} kg</el-descriptions-item>
            <el-descriptions-item label="减排比例">
              <el-tag type="success">{{ carbonData.carbon_saved_pct }}%</el-tag>
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </el-col>
      <el-col :span="12">
        <div class="card-panel">
          <div class="card-title">💶 CBAM碳关税预估</div>
          <div v-if="cbamData" style="text-align:center;padding:20px;">
            <p style="font-size:14px;color:var(--color-text-muted);">预计碳关税 (EU方向)</p>
            <p style="font-size:48px;font-weight:700;color:var(--color-accent);">€{{ cbamData.total_cbam_eur?.toFixed(2) }}</p>
            <p style="font-size:16px;color:var(--color-text-muted);">≈ ¥{{ cbamData.total_cbam_cny?.toFixed(2) }} CNY</p>
            <el-divider />
            <p style="font-size:12px;color:var(--color-text-muted);">碳排放: {{ cbamData.total_carbon_ton?.toFixed(4) }} 吨 CO₂</p>
            <p style="font-size:12px;color:var(--color-text-muted);">碳价: €{{ cbamData.cbam_carbon_price_eur }}/吨 | 汇率: {{ cbamData.eur_to_cny }}</p>
            <el-alert title="CBAM适用于出口欧盟的有色金属产品，以上为模拟参考值" type="info" :closable="false" style="margin-top:12px;" />
          </div>
        </div>
      </el-col>
    </el-row>

    <el-empty v-if="!carbonData && allResults.length > 0" description="请选择优化方案查看环保数据" />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import { orderApi, optimApi, envApi } from '@/api'

const allResults = ref<any[]>([])
const selectedResultId = ref<number | null>(null)
const carbonData = ref<any>(null)
const cbamData = ref<any>(null)
const carbonChart = ref<HTMLElement>()

onMounted(async () => {
  try {
    const orders: any = await orderApi.list({ status: 'optimized', page_size: 50 })
    if (Array.isArray(orders)) {
      for (const o of orders) {
        try {
          const results: any = await optimApi.results(o.id)
          if (Array.isArray(results)) allResults.value.push(...results)
        } catch (e) { /* continue */ }
      }
    }
  } catch (e) { /* ignore */ }
})

async function loadEmissionData() {
  if (!selectedResultId.value) return
  try {
    carbonData.value = await envApi.carbon(selectedResultId.value)
    cbamData.value = await envApi.cbam(selectedResultId.value)
    await nextTick()
    renderCarbonChart()
  } catch (e) { /* ignore */ }
}

function renderCarbonChart() {
  if (!carbonChart.value || !carbonData.value) return
  const chart = echarts.init(carbonChart.value)
  const breakdown = carbonData.value.mode_breakdown || {}
  chart.setOption({
    tooltip: { trigger: 'item' },
    series: [{
      type: 'pie', radius: ['45%', '75%'],
      label: { color: '#889' },
      data: Object.entries(breakdown).map(([mode, data]: [string, any]) => ({
        name: mode === 'road' ? '公路' : mode === 'rail' ? '铁路' : '水运',
        value: data.carbon_kg,
        itemStyle: { color: mode === 'road' ? '#e6a23c' : mode === 'rail' ? '#409eff' : '#67c23a' },
      })),
    }],
  })
}
</script>
