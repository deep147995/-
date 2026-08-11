<template>
  <div class="visualization-page">
    <h2 style="color:var(--color-text-light);margin-bottom:16px;">🗺️ 路径可视化与追踪</h2>

    <div class="card-panel">
      <el-form :inline="true">
        <el-form-item label="选择方案">
          <el-select v-model="selectedResultId" placeholder="选择优化结果" filterable style="width:400px;" @change="loadRoute">
            <el-option v-for="r in allResults" :key="r.id" :label="`订单#${r.order_id} - 方案${r.scheme_rank}`" :value="r.id" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="routeSegments.length > 0">
          <el-button type="primary" @click="startSimulation" :disabled="isSimulating">
            <el-icon><VideoPlay /></el-icon> {{ isSimulating ? '模拟中...' : '开始模拟追踪' }}
          </el-button>
          <el-button @click="stopSimulation" :disabled="!isSimulating">
            <el-icon><VideoPause /></el-icon> 停止
          </el-button>
        </el-form-item>
      </el-form>
    </div>

    <el-row :gutter="16" v-if="routeSegments.length > 0">
      <el-col :span="16">
        <div class="card-panel">
          <div class="card-title">🗺️ 动态路径渲染</div>
          <div ref="routeMapChart" style="height:500px;"></div>
          <div style="margin-top:8px;display:flex;gap:16px;flex-wrap:wrap;">
            <span><span style="color:#e6a23c;">■</span> 公路</span>
            <span><span style="color:#409eff;">■</span> 铁路</span>
            <span><span style="color:#67c23a;">■</span> 水路</span>
            <span><span style="color:#f0a500;">●</span> 换装节点</span>
            <span v-if="isSimulating"><span style="color:#f44336;font-size:16px;">⬤</span> 货物当前位置</span>
          </div>
        </div>
      </el-col>
      <el-col :span="8">
        <div class="card-panel">
          <div class="card-title">⏱️ 时间轴 (计划 vs 实际)</div>
          <el-timeline>
            <el-timeline-item v-for="(seg, i) in routeSegments" :key="i"
              :timestamp="`${seg.from_node_name} → ${seg.to_node_name}`"
              :color="i <= currentSegment ? '#f0a500' : '#5a9adc'"
              placement="top">
              <el-tag :type="seg.mode === 'rail' ? '' : seg.mode === 'waterway' ? 'success' : 'warning'" size="small">
                {{ seg.mode === 'rail' ? '铁路' : seg.mode === 'waterway' ? '水运' : '公路' }}
              </el-tag>
              <div style="font-size:11px;color:var(--color-text-muted);margin-top:4px;">
                计划: {{ seg.time_h }}h · {{ seg.distance_km }}km
                <span v-if="i <= currentSegment" style="color:var(--color-accent);margin-left:4px;">
                  {{ i < currentSegment ? '✅ 已完成' : '🔄 进行中' }}
                </span>
              </div>
            </el-timeline-item>
          </el-timeline>
        </div>
      </el-col>
    </el-row>

    <el-empty v-if="routeSegments.length === 0" description="请选择优化方案查看路径可视化" />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import { orderApi, optimApi } from '@/api'

const allResults = ref<any[]>([])
const selectedResultId = ref<number | null>(null)
const routeSegments = ref<any[]>([])
const routeMapChart = ref<HTMLElement>()
const isSimulating = ref(false)
const currentSegment = ref(-1)
let simTimer: any = null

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

async function loadRoute() {
  if (!selectedResultId.value) return
  try {
    const detail: any = await optimApi.convergence(selectedResultId.value)
    // Use the main results endpoint for segments
    for (const r of allResults.value) {
      if (r.id === selectedResultId.value) {
        routeSegments.value = r.route_segments || []
        break
      }
    }
    await nextTick()
    renderRouteMap()
  } catch (e) { routeSegments.value = [] }
}

function renderRouteMap() {
  if (!routeMapChart.value || routeSegments.value.length === 0) return
  const chart = echarts.init(routeMapChart.value)

  const nodes: any[] = []
  const links: any[] = []
  const nodeSet = new Set<string>()

  routeSegments.value.forEach((seg: any) => {
    nodeSet.add(seg.from_node_name)
    nodeSet.add(seg.to_node_name)
    links.push({
      source: seg.from_node_name,
      target: seg.to_node_name,
      label: { show: true, formatter: `${seg.distance_km}km`, fontSize: 9, color: '#889' },
      lineStyle: {
        color: seg.mode === 'rail' ? '#409eff' : seg.mode === 'waterway' ? '#67c23a' : '#e6a23c',
        width: seg.mode === 'waterway' ? 4 : 3,
        type: seg.mode === 'rail' ? 'dashed' : 'solid',
      },
    })
  })

  nodeSet.forEach(name => {
    nodes.push({ name, symbolSize: name.includes('上海') || name.includes('郴州') ? 18 : 10 })
  })

  chart.setOption({
    tooltip: {},
    series: [{
      type: 'graph', layout: 'force', roam: true,
      force: { repulsion: 150, edgeLength: [100, 250] },
      data: nodes, links: links,
      label: { show: true, color: '#e0e6ed', fontSize: 9 },
      lineStyle: { curveness: 0.1 },
    }],
  })
}

function startSimulation() {
  if (routeSegments.value.length === 0) return
  isSimulating.value = true
  currentSegment.value = 0

  simTimer = setInterval(() => {
    if (currentSegment.value < routeSegments.value.length - 1) {
      currentSegment.value++
    } else {
      stopSimulation()
    }
  }, 1500)
}

function stopSimulation() {
  isSimulating.value = false
  if (simTimer) { clearInterval(simTimer); simTimer = null }
}
</script>
