<template>
  <div class="analytics-page">
    <div class="page-header">
      <div>
        <h2>📊 数据分析中心</h2>
        <p class="subtitle">分析历史订单数据，发现物流流程优化点</p>
      </div>
      <el-form inline>
        <el-form-item label="时间范围">
          <el-date-picker
            v-model="dateRange" type="daterange" range-separator="至"
            start-placeholder="开始" end-placeholder="结束"
            value-format="YYYY-MM-DD" :shortcuts="dateShortcuts"
            @change="loadAll" style="width:260px;"
          />
        </el-form-item>
      </el-form>
    </div>

    <div v-loading="loading">
      <!-- 概览指标卡片 -->
      <el-row :gutter="16" style="margin-bottom:20px;">
        <el-col :span="6" v-for="card in overviewCards" :key="card.label">
          <el-card shadow="hover" :body-style="{ padding: '20px' }">
            <div class="metric-card">
              <div class="metric-label">{{ card.label }}</div>
              <div class="metric-value" :style="{ color: card.color }">{{ card.value }}</div>
              <div class="metric-sub">{{ card.sub }}</div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <!-- 月度趋势图 -->
      <el-card shadow="never" class="chart-card" style="margin-bottom:20px;">
        <template #header>
          <span class="card-header-title">📈 月度运营趋势</span>
          <el-tag v-if="overview.cost_trend" size="small" effect="plain" style="margin-left:8px;">
            {{ trendLabel }}
          </el-tag>
        </template>
        <v-chart v-if="trends.length" :option="trendChartOption" style="height:360px;" autoresize />
        <el-empty v-else description="暂无趋势数据" :image-size="60" />
      </el-card>

      <el-row :gutter="20">
        <!-- 承运人对比 -->
        <el-col :span="12">
          <el-card shadow="never" class="chart-card" style="margin-bottom:20px;">
            <template #header><span class="card-header-title">🚚 承运人表现对比</span></template>
            <v-chart v-if="carriers.length" :option="carrierChartOption" style="height:300px;" autoresize />
            <el-empty v-else description="暂无承运人数据" :image-size="50" />

            <!-- 承运人详细表格 -->
            <el-table v-if="carriers.length" :data="carriers" stripe size="small" style="margin-top:12px;" max-height="260">
              <el-table-column prop="carrier_name" label="承运人" min-width="110" />
              <el-table-column prop="total_orders" label="订单数" width="70" align="center" />
              <el-table-column label="均价" width="90" align="right">
                <template #default="{ row }">¥{{ row.avg_price_per_ton }}/吨</template>
              </el-table-column>
              <el-table-column label="时效" width="90" align="right">
                <template #default="{ row }">{{ row.avg_delivery_days }}天</template>
              </el-table-column>
              <el-table-column label="准点率" width="80" align="center">
                <template #default="{ row }">
                  <el-tag :type="row.on_time_rate >= 0.7 ? 'success' : 'warning'" size="small">
                    {{ (row.on_time_rate * 100).toFixed(0) }}%
                  </el-tag>
                </template>
              </el-table-column>
            </el-table>
          </el-card>
        </el-col>

        <!-- 线路分析 -->
        <el-col :span="12">
          <el-card shadow="never" class="chart-card" style="margin-bottom:20px;">
            <template #header><span class="card-header-title">🔍 线路效率分析</span></template>
            <v-chart v-if="routes.length" :option="routeChartOption" style="height:300px;" autoresize />
            <el-empty v-else description="暂无线路数据" :image-size="50" />

            <el-table v-if="routes.length" :data="routes" stripe size="small" style="margin-top:12px;" max-height="260">
              <el-table-column prop="route_name" label="线路" min-width="120" />
              <el-table-column prop="order_count" label="订单" width="55" align="center" />
              <el-table-column label="均价" width="90" align="right">
                <template #default="{ row }">¥{{ row.avg_cost_per_ton }}/吨</template>
              </el-table-column>
              <el-table-column label="距离" width="75" align="right">
                <template #default="{ row }">{{ row.avg_distance_km }}km</template>
              </el-table-column>
              <el-table-column label="耗时" width="70" align="right">
                <template #default="{ row }">{{ row.avg_time_h }}h</template>
              </el-table-column>
            </el-table>
          </el-card>
        </el-col>
      </el-row>

      <!-- 优化建议 -->
      <el-card shadow="never" style="margin-bottom:20px;">
        <template #header><span class="card-header-title">💡 智能优化建议</span></template>
        <div v-if="suggestions.length">
          <el-alert
            v-for="(s, idx) in suggestions" :key="idx"
            :title="s.title" :description="s.detail"
            :type="s.severity as any" :closable="false"
            style="margin-bottom:10px;" show-icon
          >
            <template #default v-if="s.action">
              <el-button size="small" type="primary" text style="margin-top:4px;">
                👉 {{ s.action }}
              </el-button>
            </template>
          </el-alert>
        </div>
        <el-empty v-else description="暂无优化建议" :image-size="40" />
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart, BarChart } from 'echarts/charts'
import { TitleComponent, TooltipComponent, LegendComponent, GridComponent } from 'echarts/components'
import { analyticsApi } from '@/api'

use([CanvasRenderer, LineChart, BarChart, TitleComponent, TooltipComponent, LegendComponent, GridComponent])

const loading = ref(false)
const dateRange = ref<string[]>([])
const overview = ref<any>({})
const carriers = ref<any[]>([])
const routes = ref<any[]>([])
const trends = ref<any[]>([])
const suggestions = ref<any[]>([])

const dateShortcuts = [
  { text: '近1月', value: () => { const e = new Date(); const s = new Date(); s.setMonth(s.getMonth() - 1); return [s, e] } },
  { text: '近3月', value: () => { const e = new Date(); const s = new Date(); s.setMonth(s.getMonth() - 3); return [s, e] } },
  { text: '近半年', value: () => { const e = new Date(); const s = new Date(); s.setMonth(s.getMonth() - 6); return [s, e] } },
  { text: '近1年', value: () => { const e = new Date(); const s = new Date(); s.setFullYear(s.getFullYear() - 1); return [s, e] } },
]

onMounted(() => { loadAll() })

async function loadAll() {
  loading.value = true
  const params: any = {}
  if (dateRange.value?.length === 2) {
    params.start_date = dateRange.value[0]
    params.end_date = dateRange.value[1]
  }
  try {
    const [ov, cs, rs, ts, ss] = await Promise.all([
      analyticsApi.overview(params),
      analyticsApi.carriers(params),
      analyticsApi.routes(params),
      analyticsApi.trends(params),
      analyticsApi.optimization(params),
    ])
    overview.value = ov as any
    carriers.value = (cs as any) || []
    routes.value = (rs as any) || []
    trends.value = (ts as any) || []
    suggestions.value = (ss as any) || []
  } catch { /* ignore */ }
  finally { loading.value = false }
}

const overviewCards = computed(() => {
  const o = overview.value
  return [
    { label: '总订单数', value: o.total_orders || 0, sub: `${o.completed_orders || 0} 已完成`, color: '#1A73E8' },
    { label: '总运费', value: '¥' + ((o.total_cost || 0) / 10000).toFixed(1) + '万', sub: `均价 ¥${o.avg_cost_per_ton || 0}/吨`, color: '#0F9D58' },
    { label: '平均时效', value: (o.avg_delivery_days || 0) + ' 天', sub: `完成率 ${((o.completion_rate || 0) * 100).toFixed(0)}%`, color: '#F4B400' },
    { label: '合作承运人', value: carriers.value.length + ' 家', sub: o.top_carrier?.name || '-', color: '#DB4437' },
  ]
})

const trendLabel = computed(() => {
  const t = overview.value.cost_trend
  if (t === 'down') return '📉 成本下降趋势'
  if (t === 'up') return '📈 成本上升趋势'
  return '➡️ 成本基本稳定'
})

// ---- ECharts 配置 ----
const trendChartOption = computed(() => {
  const data = trends.value
  return {
    tooltip: { trigger: 'axis' },
    legend: { data: ['运量(吨)', '运费(千元)', '平均时效(天)'], bottom: 0 },
    grid: { left: 60, right: 60, top: 20, bottom: 40 },
    xAxis: { type: 'category', data: data.map((t: any) => t.period), axisLabel: { rotate: 30, fontSize: 10 } },
    yAxis: [
      { type: 'value', name: '吨/千元' },
      { type: 'value', name: '天' },
    ],
    series: [
      {
        name: '运量(吨)', type: 'bar', yAxisIndex: 0,
        data: data.map((t: any) => t.total_weight),
        itemStyle: { color: '#1A73E8', borderRadius: [4, 4, 0, 0] },
      },
      {
        name: '运费(千元)', type: 'bar', yAxisIndex: 0,
        data: data.map((t: any) => Math.round(t.total_cost / 1000)),
        itemStyle: { color: '#0F9D58', borderRadius: [4, 4, 0, 0] },
      },
      {
        name: '平均时效(天)', type: 'line', yAxisIndex: 1,
        data: data.map((t: any) => t.avg_delivery_days),
        lineStyle: { color: '#F4B400', width: 2 },
        itemStyle: { color: '#F4B400' },
      },
    ],
  }
})

const carrierChartOption = computed(() => {
  const data = carriers.value
  return {
    tooltip: { trigger: 'axis' },
    legend: { bottom: 0 },
    grid: { left: 100, right: 30, top: 10, bottom: 40 },
    xAxis: { type: 'value' },
    yAxis: {
      type: 'category',
      data: data.map((c: any) => c.carrier_name),
      axisLabel: { fontSize: 10, width: 90, overflow: 'truncate' },
    },
    series: [
      {
        name: '订单数', type: 'bar',
        data: data.map((c: any) => c.total_orders),
        itemStyle: { color: '#1A73E8', borderRadius: [0, 4, 4, 0] },
        label: { show: true, position: 'right', fontSize: 10 },
      },
    ],
  }
})

const routeChartOption = computed(() => {
  const data = routes.value.slice(0, 8)
  return {
    tooltip: { trigger: 'axis' },
    legend: { bottom: 0 },
    grid: { left: 100, right: 30, top: 10, bottom: 40 },
    xAxis: { type: 'value', name: '元/吨' },
    yAxis: {
      type: 'category',
      data: data.map((r: any) => r.route_name),
      axisLabel: { fontSize: 10, width: 100, overflow: 'truncate' },
    },
    series: [
      {
        name: '均价(元/吨)', type: 'bar',
        data: data.map((r: any) => r.avg_cost_per_ton),
        itemStyle: {
          color: (params: any) => {
            const val = params.value
            if (val > 150) return '#DB4437'
            if (val > 100) return '#F4B400'
            return '#0F9D58'
          },
          borderRadius: [0, 4, 4, 0],
        },
        label: { show: true, position: 'right', fontSize: 10, formatter: '¥{c}' },
      },
    ],
  }
})
</script>

<style scoped lang="scss">
.analytics-page { max-width: 1400px; margin: 0 auto; }
.page-header {
  display: flex; justify-content: space-between; align-items: flex-start;
  margin-bottom: 20px; flex-wrap: wrap; gap: 12px;
  h2 { font-size: 20px; font-weight: 600; }
}
.subtitle { color: var(--color-text-secondary); margin: 4px 0 0; font-size: 13px; }
.chart-card { }
.card-header-title { font-weight: 600; font-size: 15px; }
.metric-card {
  text-align: center;
  .metric-label { font-size: 13px; color: var(--color-text-secondary); margin-bottom: 8px; }
  .metric-value { font-size: 28px; font-weight: 700; }
  .metric-sub { font-size: 12px; color: var(--color-text-muted); margin-top: 4px; }
}
</style>
