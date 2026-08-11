<template>
  <div class="monitoring-page">
    <h2 style="color:var(--color-text-light);margin-bottom:16px;">🖥️ 换装节点效能监控</h2>

    <el-row :gutter="16" style="margin-bottom:16px;">
      <el-col :span="6" v-for="kpi in kpis" :key="kpi.label">
        <div class="kpi-card"><div class="kpi-value">{{ kpi.value }}</div><div class="kpi-label">{{ kpi.label }}</div></div>
      </el-col>
    </el-row>

    <el-row :gutter="16">
      <el-col :span="16">
        <div class="card-panel">
          <div class="card-title">📍 节点网络图</div>
          <div ref="mapChart" style="height:480px;"></div>
        </div>
      </el-col>
      <el-col :span="8">
        <div class="card-panel">
          <div class="card-title">⚠️ 瓶颈告警</div>
          <div v-if="bottlenecks.length === 0" style="color:var(--color-text-muted);text-align:center;padding:20px;">✅ 当前无瓶颈节点</div>
          <el-alert v-for="b in bottlenecks" :key="b.node_id + b.mode" :title="`${b.node_name} - ${modeLabel(b.mode)}`" :description="`利用率 ${b.utilization_pct}% | 排队 ${b.queue_h}h`" :type="b.severity === 'critical' ? 'error' : 'warning'" :closable="false" style="margin-bottom:8px;" />
        </div>
      </el-col>
    </el-row>

    <div class="card-panel" style="margin-top:16px;">
      <div class="card-title">📋 节点列表</div>
      <el-table :data="nodes" size="small" stripe @row-click="showNodeDetail">
        <el-table-column prop="code" label="编码" width="70" />
        <el-table-column prop="name" label="名称" width="180" />
        <el-table-column prop="city" label="城市" width="80" />
        <el-table-column prop="node_type" label="类型" width="100" />
        <el-table-column label="饱和度" width="150">
          <template #default="{ row }">
            <el-progress :percentage="row.overall_utilization_pct || 0" :color="row.overall_utilization_pct > 80 ? '#f44336' : row.overall_utilization_pct > 60 ? '#ff9800' : '#00c853'" :stroke-width="16" />
          </template>
        </el-table-column>
        <el-table-column prop="current_queue_h" label="排队(h)" width="90" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'congested' ? 'danger' : row.status === 'busy' ? 'warning' : 'success'" size="small">{{ row.status === 'normal' ? '正常' : row.status === 'busy' ? '繁忙' : '拥堵' }}</el-tag>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 节点详情抽屉 -->
    <el-drawer v-model="drawerVisible" :title="detailNode?.name" size="450px">
      <template v-if="detailNode">
        <el-descriptions :column="1" border size="small">
          <el-descriptions-item label="节点编码">{{ detailNode.code }}</el-descriptions-item>
          <el-descriptions-item label="城市">{{ detailNode.city }}</el-descriptions-item>
          <el-descriptions-item label="类型">{{ detailNode.node_type }}</el-descriptions-item>
          <el-descriptions-item label="状态">{{ detailNode.status }}</el-descriptions-item>
          <el-descriptions-item label="当前排队">{{ detailNode.current_queue_h }}h</el-descriptions-item>
        </el-descriptions>
        <div style="margin-top:16px;">
          <h4>运力详情</h4>
          <div v-if="detailNode.capacity" v-for="(cap, mode) in detailNode.capacity" :key="mode" style="margin:8px 0;">
            <span>{{ modeLabel(mode as string) }}</span>
            <el-progress :percentage="(cap as any).utilization_pct || 0" :color="(cap as any).utilization_pct > 80 ? '#f44336' : '#00c853'" :stroke-width="12" style="margin-top:4px;" />
            <span style="font-size:11px;color:var(--color-text-muted);">{{ (cap as any).used }}/{{ (cap as any).total }}</span>
          </div>
        </div>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import { nodeApi } from '@/api'

const nodes = ref<any[]>([])
const bottlenecks = ref<any[]>([])
const kpis = ref([{ label: '活跃节点', value: '--' }, { label: '预警节点', value: '--' }, { label: '平均利用率', value: '--' }, { label: '拥堵节点', value: '--' }])
const mapChart = ref<HTMLElement>()
const drawerVisible = ref(false)
const detailNode = ref<any>(null)

function modeLabel(m: string) { const mp: Record<string, string> = { road: '公路', rail: '铁路', waterway: '水路' }; return mp[m] || m }

onMounted(async () => {
  await loadData()
})

async function loadData() {
  try {
    const list: any = await nodeApi.list()
    nodes.value = Array.isArray(list) ? list : []
    const bot: any = await nodeApi.bottlenecks()
    bottlenecks.value = Array.isArray(bot) ? bot : []

    const congested = nodes.value.filter(n => n.status === 'congested').length
    const avgUtil = nodes.value.reduce((s: number, n: any) => s + (n.overall_utilization_pct || 0), 0) / (nodes.value.length || 1)
    kpis.value = [
      { label: '活跃节点', value: String(nodes.value.length) },
      { label: '预警节点', value: String(bottlenecks.value.length) },
      { label: '平均利用率', value: avgUtil.toFixed(1) + '%' },
      { label: '拥堵节点', value: String(congested) },
    ]

    await nextTick()
    renderMap()
  } catch (e) { /* ignore */ }
}

function renderMap() {
  if (!mapChart.value) return
  const chart = echarts.init(mapChart.value)
  const nodeData = nodes.value.map(n => ({
    name: n.name,
    value: [n.lng, n.lat, n.overall_utilization_pct || 0],
    itemStyle: { color: n.status === 'congested' ? '#f44336' : n.status === 'busy' ? '#ff9800' : '#00c853' },
  }))
  chart.setOption({
    tooltip: { trigger: 'item', formatter: (p: any) => `${p.name}<br/>利用率: ${p.value[2]}%` },
    xAxis: { type: 'value', show: false, min: 110, max: 124 },
    yAxis: { type: 'value', show: false, min: 24, max: 33 },
    series: [{
      type: 'scatter', data: nodeData, symbolSize: (val: number[]) => Math.max(10, val[2] * 0.3),
      label: { show: true, formatter: (p: any) => p.name, fontSize: 10, color: '#889' },
    }],
  })
}

async function showNodeDetail(row: any) {
  try {
    const detail: any = await nodeApi.detail(row.id)
    detailNode.value = detail
    drawerVisible.value = true
  } catch (e) { /* ignore */ }
}
</script>
