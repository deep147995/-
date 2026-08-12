<template>
  <div class="prediction-page">
    <div class="page-header">
      <div>
        <h2>📈 订单需求预测</h2>
        <p class="subtitle">基于历史数据分析，预测未来订单需求趋势</p>
      </div>
      <el-button type="primary" :loading="refreshing" @click="doRefresh">
        刷新预测
      </el-button>
    </div>

    <div v-loading="loading">
      <!-- 趋势图 -->
      <el-row :gutter="20">
        <el-col :span="16">
          <el-card shadow="never" class="chart-card">
            <template #header>
              <span class="card-header-title">📊 月度运量趋势 & 预测</span>
              <el-tag v-if="prediction.confidence !== undefined" size="small" effect="plain" style="margin-left:8px;">
                置信度 {{ (prediction.confidence * 100).toFixed(0) }}%
              </el-tag>
            </template>
            <v-chart :option="trendChartOption" style="height:380px;" autoresize />
          </el-card>
        </el-col>

        <!-- 货物类型分布 -->
        <el-col :span="8">
          <el-card shadow="never" class="chart-card">
            <template #header>
              <span class="card-header-title">📦 货物类型分布</span>
            </template>
            <v-chart v-if="prediction.cargo_distribution?.length" :option="cargoChartOption" style="height:380px;" autoresize />
            <el-empty v-else description="暂无数据" :image-size="60" />
          </el-card>
        </el-col>
      </el-row>

      <!-- 热门线路 + 预测表 -->
      <el-row :gutter="20" style="margin-top:20px;">
        <el-col :span="12">
          <el-card shadow="never" class="chart-card">
            <template #header>
              <span class="card-header-title">🔥 热门线路预测</span>
            </template>
            <v-chart v-if="prediction.top_routes?.length" :option="routeChartOption" style="height:320px;" autoresize />
            <el-empty v-else description="暂无数据" :image-size="60" />
          </el-card>
        </el-col>

        <!-- 未来预测表 -->
        <el-col :span="12">
          <el-card shadow="never" class="chart-card">
            <template #header>
              <span class="card-header-title">📅 未来 {{ prediction.forecast?.length || 6 }} 个月预测</span>
            </template>
            <el-table :data="prediction.forecast || []" stripe size="small" max-height="320">
              <el-table-column prop="period" label="月份" width="100" />
              <el-table-column prop="predicted_volume" label="预测运量(吨)" width="120">
                <template #default="{ row }">{{ row.predicted_volume?.toFixed(1) }}</template>
              </el-table-column>
              <el-table-column prop="predicted_orders" label="预测订单数" width="110" />
              <el-table-column label="置信度" width="90">
                <template #default="{ row }">
                  <el-progress :percentage="(row.confidence * 100).toFixed(0)" :stroke-width="6" :show-text="true" />
                </template>
              </el-table-column>
              <el-table-column label="趋势因子" width="100">
                <template #default="{ row }">
                  <el-tag :type="row.trend_factor >= 1 ? 'success' : 'warning'" size="small">
                    {{ (row.trend_factor * 100 - 100).toFixed(0) }}%
                  </el-tag>
                </template>
              </el-table-column>
            </el-table>
          </el-card>
        </el-col>
      </el-row>

      <!-- 建议行动 -->
      <el-row style="margin-top:20px;">
        <el-col :span="24">
          <el-card shadow="never">
            <template #header>
              <span class="card-header-title">💡 智能建议</span>
            </template>
            <div v-if="prediction.suggestions?.length">
              <el-alert
                v-for="(s, idx) in prediction.suggestions"
                :key="idx"
                :title="s.title"
                :description="s.detail"
                :type="s.type === 'capacity' ? 'warning' : s.type === 'data' ? 'error' : 'info'"
                :closable="false"
                style="margin-bottom:8px;"
                show-icon
              />
            </div>
            <el-empty v-else description="暂无建议" :image-size="40" />
          </el-card>
        </el-col>
      </el-row>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart, BarChart, PieChart } from 'echarts/charts'
import {
  TitleComponent, TooltipComponent, LegendComponent,
  GridComponent, ToolboxComponent,
} from 'echarts/components'
import { predictionApi } from '@/api'

use([CanvasRenderer, LineChart, BarChart, PieChart,
  TitleComponent, TooltipComponent, LegendComponent, GridComponent, ToolboxComponent])

const loading = ref(false)
const refreshing = ref(false)
const prediction = ref<any>({
  trend: [], forecast: [], top_routes: [],
  cargo_distribution: [], suggestions: [], confidence: 0,
})

onMounted(() => { fetchData() })

async function fetchData() {
  loading.value = true
  try {
    prediction.value = await predictionApi.demand()
  } catch { /* ignore */ }
  finally { loading.value = false }
}

async function doRefresh() {
  refreshing.value = true
  try {
    await predictionApi.refresh()
    ElMessage.success('预测数据已刷新')
    await fetchData()
  } catch { /* ignore */ }
  finally { refreshing.value = false }
}

// ECharts 配置
const trendChartOption = computed(() => {
  const trend = prediction.value.trend || []
  const periods = trend.map((t: any) => t.period)
  const weights = trend.map((t: any) => t.total_weight)
  // 标记预测部分
  const pieces = trend.map((t: any, i: number) => {
    if (t.is_predicted && i > 0 && !trend[i - 1].is_predicted) {
      return { name: '预测值', type: 'line', itemStyle: { color: '#F4B400' } }
    }
    return {}
  })

  return {
    tooltip: { trigger: 'axis' },
    legend: { data: ['运量(吨)', '预测值'], bottom: 0 },
    grid: { left: 60, right: 30, top: 20, bottom: 40 },
    xAxis: { type: 'category', data: periods, axisLabel: { rotate: 30, fontSize: 11 } },
    yAxis: { type: 'value', name: '运量(吨)' },
    series: [
      {
        name: '运量(吨)', type: 'line', data: weights, smooth: true,
        lineStyle: { width: 3, color: '#1A73E8' },
        itemStyle: { color: '#1A73E8' },
        areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [{ offset: 0, color: 'rgba(26,115,232,0.2)' }, { offset: 1, color: 'rgba(26,115,232,0)' }] } },
        markArea: getMarkArea(trend),
      },
    ],
  }
})

function getMarkArea(trend: any[]) {
  if (!trend.length) return undefined
  const predStart = trend.findIndex((t: any) => t.is_predicted)
  if (predStart < 0) return undefined
  return {
    silent: true,
    itemStyle: { color: 'rgba(244,180,0,0.08)' },
    data: [[{ xAxis: trend[predStart]?.period }, { xAxis: trend[trend.length - 1]?.period }]],
  }
}

const cargoChartOption = computed(() => {
  const data = prediction.value.cargo_distribution || []
  return {
    tooltip: { trigger: 'item', formatter: '{b}: {c} 单 ({d}%)' },
    legend: { orient: 'vertical', right: 10, top: 'center' },
    series: [{
      type: 'pie', radius: ['40%', '70%'], center: ['40%', '50%'],
      data: data.map((d: any) => ({ name: d.label, value: d.count })),
      emphasis: { itemStyle: { shadowBlur: 10, shadowOffsetX: 0, shadowColor: 'rgba(0,0,0,0.5)' } },
      label: { formatter: '{b}\n{d}%' },
    }],
  }
})

const routeChartOption = computed(() => {
  const routes = prediction.value.top_routes || []
  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    legend: { data: ['历史订单数', '预测下月运量'], bottom: 0 },
    grid: { left: 100, right: 30, top: 10, bottom: 40 },
    xAxis: { type: 'value' },
    yAxis: {
      type: 'category',
      data: routes.map((r: any) => r.route_name).reverse(),
      axisLabel: { fontSize: 11 },
    },
    series: [
      {
        name: '历史订单数', type: 'bar',
        data: routes.map((r: any) => r.order_count).reverse(),
        itemStyle: { color: '#1A73E8', borderRadius: [0, 4, 4, 0] },
      },
      {
        name: '预测下月运量', type: 'bar',
        data: routes.map((r: any) => Math.round(r.predicted_next_volume)).reverse(),
        itemStyle: { color: '#F4B400', borderRadius: [0, 4, 4, 0] },
      },
    ],
  }
})
</script>

<style scoped lang="scss">
.prediction-page { max-width: 1300px; margin: 0 auto; }
.page-header {
  display: flex; justify-content: space-between; align-items: flex-start;
  margin-bottom: 20px;
  h2 { font-size: 20px; font-weight: 600; }
}
.subtitle { color: var(--color-text-secondary); margin: 4px 0 0; font-size: 13px; }
.chart-card { margin-bottom: 0; }
.card-header-title { font-weight: 600; font-size: 15px; }
</style>
