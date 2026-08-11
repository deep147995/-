<template>
  <div class="dashboard">
    <h2 style="margin-bottom:20px;color:var(--color-text-light);">📊 运营概览</h2>

    <!-- KPI卡片 -->
    <el-row :gutter="16" style="margin-bottom:20px;">
      <el-col :span="6" v-for="kpi in kpis" :key="kpi.label">
        <div class="kpi-card fade-in-up">
          <div class="kpi-value">{{ kpi.value }}</div>
          <div class="kpi-label">{{ kpi.label }}</div>
          <div class="kpi-trend" :class="kpi.trend">
            {{ kpi.trendText }}
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- 图表行 -->
    <el-row :gutter="16">
      <el-col :span="14">
        <div class="card-panel">
          <div class="card-title">📈 近期优化趋势</div>
          <div ref="trendChart" style="height:300px;"></div>
        </div>
      </el-col>
      <el-col :span="10">
        <div class="card-panel">
          <div class="card-title">🚛 运力利用率概览</div>
          <div ref="capacityChart" style="height:300px;"></div>
        </div>
      </el-col>
    </el-row>

    <!-- 最近订单 -->
    <div class="card-panel" style="margin-top:16px;">
      <div class="card-title">📋 最近订单</div>
      <el-table :data="recentOrders" stripe size="small">
        <el-table-column prop="order_no" label="订单号" width="160" />
        <el-table-column prop="cargo_name" label="货物" width="120" />
        <el-table-column prop="origin_name" label="起点" width="150" />
        <el-table-column prop="destination_name" label="终点" width="150" />
        <el-table-column prop="weight_ton" label="重量(吨)" width="100" />
        <el-table-column prop="time_window_h" label="时效(h)" width="80" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button size="small" type="primary" link @click="$router.push('/optimization')">优化</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import * as echarts from 'echarts'
import { dashApi, orderApi } from '@/api'

const kpis = ref([
  { label: '订单总数', value: '--', trend: 'up', trendText: '' },
  { label: '优化完成率', value: '--', trend: 'up', trendText: '' },
  { label: 'CO₂减排(kg)', value: '--', trend: 'up', trendText: '' },
  { label: '总成本节省(万元)', value: '--', trend: 'up', trendText: '' },
])

const recentOrders = ref<any[]>([])
const trendChart = ref<HTMLElement>()
const capacityChart = ref<HTMLElement>()

function statusType(s: string) { return s === 'optimized' ? 'success' : s === 'pending' ? 'warning' : 'info' }
function statusLabel(s: string) { const m: Record<string, string> = { pending: '待优化', optimizing: '优化中', optimized: '已优化', executing: '执行中', completed: '已完成' }; return m[s] || s }

onMounted(async () => {
  try {
    const stats: any = await dashApi.statistics()
    kpis.value = [
      { label: '订单总数', value: String(stats.total_orders || 0), trend: 'up', trendText: '累计' },
      { label: '优化完成率', value: (stats.optimization_rate || 0) + '%', trend: 'up', trendText: `${stats.optimized_orders || 0}个已优化` },
      { label: 'CO₂减排(kg)', value: String(Math.round(stats.avg_carbon_saved_kg || 0)), trend: 'up', trendText: '单均减排' },
      { label: '总成本节省(万元)', value: ((stats.total_cost_saved_yuan || 0) / 10000).toFixed(1), trend: 'up', trendText: '对比纯公路' },
    ]
  } catch (e) { /* 使用默认值 */ }

  try {
    const orders: any = await orderApi.list({ page_size: 10 })
    recentOrders.value = Array.isArray(orders) ? orders : []
  } catch (e) { recentOrders.value = [] }

  // 趋势图
  if (trendChart.value) {
    const chart = echarts.init(trendChart.value)
    chart.setOption({
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'category', data: ['08/01', '08/03', '08/05', '08/07', '08/09', '08/11'], axisLabel: { color: '#889' } },
      yAxis: { type: 'value', axisLabel: { color: '#889' } },
      series: [
        { name: '优化订单数', type: 'bar', data: [3, 5, 8, 12, 15, 18], itemStyle: { color: '#f0a500' } },
        { name: '成本节省(万元)', type: 'line', data: [1.2, 2.5, 4.0, 6.2, 8.5, 10.3], itemStyle: { color: '#00c853' } },
      ],
    })
  }

  // 运力图
  if (capacityChart.value) {
    const chart = echarts.init(capacityChart.value)
    chart.setOption({
      tooltip: { trigger: 'item' },
      series: [{
        type: 'pie', radius: ['50%', '75%'],
        label: { color: '#889' },
        data: [
          { value: 65, name: '公路(正常)', itemStyle: { color: '#5a9adc' } },
          { value: 28, name: '铁路(宽松)', itemStyle: { color: '#00c853' } },
          { value: 7, name: '水运(紧张)', itemStyle: { color: '#ff9800' } },
        ],
      }],
    })
  }
})
</script>
