<template>
  <div class="optimization-page">
    <h2 style="color:var(--color-text-light);margin-bottom:16px;">🧬 智能优化中心</h2>

    <!-- 配置区 -->
    <div class="card-panel">
      <el-row :gutter="16">
        <el-col :span="16">
          <div class="card-title">📦 优化参数配置</div>
          <el-form :inline="true" :model="config" label-width="100px" size="small">
            <el-form-item label="选择订单">
              <el-select v-model="config.orderId" placeholder="选择待优化订单" filterable style="width:300px;">
                <el-option v-for="o in pendingOrders" :key="o.id" :label="`${o.order_no} - ${o.cargo_name} (${o.origin_name}→${o.destination_name})`" :value="o.id" />
              </el-select>
            </el-form-item>
            <el-form-item label="种群规模">
              <el-input-number v-model="gaParams.pop_size" :min="20" :max="500" :step="10" />
            </el-form-item>
            <el-form-item label="最大代数">
              <el-input-number v-model="gaParams.max_generations" :min="20" :max="1000" :step="10" />
            </el-form-item>
            <el-form-item label="交叉率">
              <el-input-number v-model="gaParams.crossover_rate" :min="0.1" :max="1.0" :step="0.05" :precision="2" />
            </el-form-item>
            <el-form-item label="变异率">
              <el-input-number v-model="gaParams.mutation_rate" :min="0.01" :max="0.5" :step="0.01" :precision="2" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" size="large" @click="startOptimization" :loading="isRunning" :disabled="!config.orderId">
                <el-icon><Cpu /></el-icon> {{ isRunning ? '优化中...' : '开始优化' }}
              </el-button>
            </el-form-item>
          </el-form>
        </el-col>
        <el-col :span="8">
          <div class="card-title">📊 快速统计</div>
          <div style="display:flex;flex-direction:column;gap:8px;">
            <div style="display:flex;justify-content:space-between;"><span>待优化订单</span><strong>{{ pendingOrders.length }}</strong></div>
            <div style="display:flex;justify-content:space-between;"><span>已优化订单</span><strong>{{ optimizedCount }}</strong></div>
            <div v-if="currentResult" style="display:flex;justify-content:space-between;"><span>最优方案成本</span><strong class="number-highlight" style="font-size:20px;">¥{{ currentResult.total_cost?.toLocaleString() }}</strong></div>
          </div>
        </el-col>
      </el-row>
    </div>

    <!-- 进度条 -->
    <div v-if="isRunning" class="card-panel pulse" style="text-align:center;">
      <div class="card-title">🔄 GA迭代进行中...</div>
      <el-progress :percentage="Math.round(taskStatus.progress * 100)" :stroke-width="20" :color="'#f0a500'" />
      <p style="margin-top:8px;color:var(--color-text-muted);">
        第 {{ taskStatus.current_gen }} / {{ taskStatus.total_generations }} 代
        | 当前最优: {{ taskStatus.best_fitness || '--' }}
      </p>
    </div>

    <!-- 结果区 -->
    <div v-if="schemes.length > 0" class="fade-in-up">
      <el-tabs v-model="activeTab" type="border-card">
        <!-- Tab 1: 方案总览 -->
        <el-tab-pane label="📊 方案总览" name="overview">
          <el-row :gutter="16">
            <el-col :span="14">
              <div class="card-panel">
                <div class="card-title">最优方案</div>
                <el-table :data="schemes" size="small" stripe highlight-current-row @row-click="selectScheme" :row-class-name="({row}: any) => row.scheme_rank === 1 ? 'best-row' : ''">
                  <el-table-column prop="scheme_rank" label="排名" width="60" />
                  <el-table-column label="路径" width="220">
                    <template #default="{ row }">
                      <span v-for="(nid, i) in row.route_sequence" :key="i">
                        {{ nodeNames[nid] || 'N'+nid }}<span v-if="i < row.route_sequence.length - 1"> → </span>
                      </span>
                    </template>
                  </el-table-column>
                  <el-table-column label="方式" width="150">
                    <template #default="{ row }">
                      <el-tag v-for="(m, i) in row.mode_sequence" :key="i" size="small" :type="m === 'rail' ? 'primary' : m === 'waterway' ? 'success' : 'warning'" style="margin:1px;">{{ modeLabel(m) }}</el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column prop="total_cost" label="总成本(元)" width="120" sortable />
                  <el-table-column prop="total_time_h" label="耗时(h)" width="90" sortable />
                  <el-table-column prop="total_carbon_kg" label="碳排放(kg)" width="110" sortable />
                </el-table>
              </div>
            </el-col>
            <el-col :span="10">
              <div class="card-panel">
                <div class="card-title">方案雷达对比</div>
                <div ref="radarChart" style="height:300px;"></div>
              </div>
            </el-col>
          </el-row>
        </el-tab-pane>

        <!-- Tab 2: 成本拆解 -->
        <el-tab-pane label="💰 成本拆解" name="cost">
          <el-row :gutter="16">
            <el-col :span="12">
              <div class="card-panel">
                <div class="card-title">成本瀑布图</div>
                <div ref="waterfallChart" style="height:350px;"></div>
              </div>
            </el-col>
            <el-col :span="12">
              <div class="card-panel">
                <div class="card-title">成本明细 (方案{{ selectedScheme?.scheme_rank }})</div>
                <el-descriptions :column="1" border size="small" v-if="selectedScheme">
                  <el-descriptions-item label="运输成本 C_transport">¥{{ selectedScheme.transport_cost?.toLocaleString() }}</el-descriptions-item>
                  <el-descriptions-item label="换装成本 C_transship">¥{{ selectedScheme.transship_cost?.toLocaleString() }}</el-descriptions-item>
                  <el-descriptions-item label="时间成本 C_time">¥{{ selectedScheme.time_cost?.toLocaleString() }}</el-descriptions-item>
                  <el-descriptions-item label="货损成本 C_damage">¥{{ selectedScheme.damage_cost?.toLocaleString() }}</el-descriptions-item>
                  <el-descriptions-item label="惩罚成本 C_penalty">¥{{ selectedScheme.penalty_cost?.toLocaleString() }}</el-descriptions-item>
                  <el-descriptions-item label="综合总成本">
                    <strong style="color:var(--color-accent);font-size:18px;">¥{{ selectedScheme.total_cost?.toLocaleString() }}</strong>
                  </el-descriptions-item>
                </el-descriptions>
              </div>
            </el-col>
          </el-row>
        </el-tab-pane>

        <!-- Tab 3: 路径地图 -->
        <el-tab-pane label="🗺️ 路径地图" name="map">
          <div class="card-panel">
            <div class="card-title">最优路径可视化</div>
            <div ref="routeMap" style="height:500px;background:var(--color-bg-dark);border-radius:8px;"></div>
          </div>
        </el-tab-pane>

        <!-- Tab 4: 敏感性分析 -->
        <el-tab-pane label="🔬 敏感性分析" name="sensitivity">
          <div class="card-panel">
            <div class="card-title">参数敏感性分析工作台</div>
            <el-row :gutter="16">
              <el-col :span="6">
                <div style="margin-bottom:12px;">
                  <label>分析参数</label>
                  <el-select v-model="sensParam" style="width:100%;margin-top:4px;">
                    <el-option label="货值 (value_per_ton)" value="value_per_ton" />
                    <el-option label="时效窗口 (time_window_h)" value="time_window_h" />
                  </el-select>
                </div>
                <div style="margin-bottom:12px;">
                  <label>范围: {{ sensRange[0] }} ~ {{ sensRange[1] }}</label>
                  <el-slider v-model="sensRange" range :min="sensParam === 'value_per_ton' ? 5000 : 12" :max="sensParam === 'value_per_ton' ? 200000 : 240" :step="sensParam === 'value_per_ton' ? 5000 : 12" style="margin-top:8px;" />
                </div>
                <el-button type="primary" @click="runSensitivity" :loading="sensLoading">开始分析</el-button>
              </el-col>
              <el-col :span="18">
                <div ref="sensitivityChart" style="height:350px;"></div>
                <div v-if="sensSwitchPoints.length" style="margin-top:12px;">
                  <el-alert v-for="(sp, i) in sensSwitchPoints" :key="i" :title="`拐点 @ ${sp.param_value}: ${sp.prev_modes.join('→')} 切换为 ${sp.curr_modes.join('→')}, 成本变化 ¥${sp.cost_change}`" type="warning" :closable="false" style="margin-bottom:4px;" />
                </div>
              </el-col>
            </el-row>
          </div>
        </el-tab-pane>

        <!-- Tab 5: GA收敛 -->
        <el-tab-pane label="📉 GA收敛" name="convergence">
          <div class="card-panel">
            <div class="card-title">遗传算法收敛曲线</div>
            <div ref="convergenceChart" style="height:400px;"></div>
            <div style="margin-top:12px;color:var(--color-text-muted);">
              {{ convergenceData.length > 0 ? `共${convergenceData.length}代收敛 | 初始最优: ¥${convergenceData[0]?.best_fitness?.toLocaleString() || '--'} → 最终最优: ¥${convergenceData[convergenceData.length - 1]?.best_fitness?.toLocaleString() || '--'}` : '' }}
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick, watch, computed } from 'vue'
import { useRoute } from 'vue-router'
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import { orderApi, optimApi, sensitivityApi, refApi, nodeApi } from '@/api'
import type { SchemeResult, TaskStatus, SensitivityResult } from '@/types'

const route = useRoute()

// 状态
const pendingOrders = ref<any[]>([])
const optimizedCount = ref(0)
const isRunning = ref(false)
const schemes = ref<SchemeResult[]>([])
const selectedScheme = ref<SchemeResult | null>(null)
const currentResult = ref<SchemeResult | null>(null)
const convergenceData = ref<any[]>([])
const nodeNames = ref<Record<number, string>>({})
const activeTab = ref('overview')

const config = ref({ orderId: null as any })
const gaParams = ref({ pop_size: 100, max_generations: 200, crossover_rate: 0.80, mutation_rate: 0.15, elite_count: 5, tournament_size: 3, stagnation_limit: 30 })
const taskStatus = ref<TaskStatus>({ task_id: '', status: '', progress: 0, current_gen: 0, total_generations: 0, message: '' })

// 敏感性分析
const sensParam = ref('value_per_ton')
const sensRange = ref([10000, 100000])
const sensLoading = ref(false)
const sensSwitchPoints = ref<any[]>([])

// 图表refs
const radarChart = ref<HTMLElement>()
const waterfallChart = ref<HTMLElement>()
const routeMap = ref<HTMLElement>()
const sensitivityChart = ref<HTMLElement>()
const convergenceChart = ref<HTMLElement>()

function modeLabel(m: string) { const mp: Record<string, string> = { road: '🚚公路', rail: '🚂铁路', waterway: '🚢水运' }; return mp[m] || m }

onMounted(async () => {
  await loadOrders()
  await loadNodeNames()
  // 从URL参数预选订单
  const orderId = route.query.orderId
  if (orderId) config.value.orderId = Number(orderId)
})

async function loadOrders() {
  try {
    const all: any = await orderApi.list({ page_size: 100 })
    const list = Array.isArray(all) ? all : []
    pendingOrders.value = list.filter((o: any) => o.status === 'pending' || o.status === 'optimized')
    optimizedCount.value = list.filter((o: any) => o.status === 'optimized').length
  } catch (e) { /* ignore */ }
}

async function loadNodeNames() {
  try {
    const nodes: any = await refApi.nodes()
    const map: Record<number, string> = {}
    if (Array.isArray(nodes)) nodes.forEach((n: any) => { map[n.value] = n.label.split(' ')[0] || n.label })
    nodeNames.value = map
  } catch (e) { /* ignore */ }
}

// 轮询任务状态
let pollTimer: any = null

async function startOptimization() {
  if (!config.value.orderId) { ElMessage.warning('请选择订单'); return }
  isRunning.value = true
  schemes.value = []
  convergenceData.value = []

  try {
    const res: any = await optimApi.single({ order_id: config.value.orderId, ga_params: gaParams.value })
    const taskId = res.task_id
    taskStatus.value = { task_id: taskId, status: 'queued', progress: 0, current_gen: 0, total_generations: gaParams.value.max_generations, message: '已提交' }

    // 轮询
    pollTimer = setInterval(async () => {
      try {
        const status: any = await optimApi.taskStatus(taskId)
        taskStatus.value = status
        if (status.status === 'completed') {
          clearInterval(pollTimer!)
          isRunning.value = false
          ElMessage.success(status.message || '优化完成！')
          await loadResults()
        } else if (status.status === 'failed') {
          clearInterval(pollTimer!)
          isRunning.value = false
          ElMessage.error(status.message || '优化失败')
        }
      } catch (e) { /* continue polling */ }
    }, 500)
  } catch (e) {
    isRunning.value = false
  }
}

async function loadResults() {
  if (!config.value.orderId) return
  try {
    const results: any = await optimApi.results(config.value.orderId)
    if (Array.isArray(results)) {
      schemes.value = results
      currentResult.value = results[0] || null
      selectedScheme.value = results[0] || null
      if (results[0]) {
        convergenceData.value = results[0].convergence_data || []
        await nextTick()
        renderAllCharts()
        activeTab.value = 'overview'
      }
    }
    await loadOrders() // 刷新计数
  } catch (e) { /* ignore */ }
}

function selectScheme(row: SchemeResult) {
  selectedScheme.value = row
  nextTick(() => renderWaterfallChart())
}

async function runSensitivity() {
  if (!config.value.orderId) { ElMessage.warning('请先选择订单'); return }
  sensLoading.value = true
  try {
    const res: any = await sensitivityApi.analyze({
      order_id: config.value.orderId,
      param_name: sensParam.value,
      param_range: sensRange.value,
      steps: 10,
    })
    sensSwitchPoints.value = res.switch_points || []
    await nextTick()
    renderSensitivityChart(res)
    ElMessage.success('敏感性分析完成')
  } catch (e) { /* ignore */ }
  finally { sensLoading.value = false }
}

// ===== ECharts 渲染 =====
function renderAllCharts() {
  renderRadarChart()
  renderWaterfallChart()
  renderRouteMapChart()
  renderConvergenceChart()
}

function renderRadarChart() {
  if (!radarChart.value || schemes.value.length < 2) return
  const chart = echarts.init(radarChart.value)
  const dims = ['运输成本', '换装成本', '时间成本', '货损成本', '碳排放']
  const maxVals = dims.map(d => {
    const key = d === '运输成本' ? 'transport_cost' : d === '换装成本' ? 'transship_cost' : d === '时间成本' ? 'time_cost' : d === '货损成本' ? 'damage_cost' : 'total_carbon_kg'
    return Math.max(...schemes.value.map((s: any) => s[key] || 0)) * 1.2
  })
  chart.setOption({
    tooltip: {},
    legend: { data: schemes.value.map(s => `方案${s.scheme_rank}`), textStyle: { color: '#889' } },
    radar: { indicator: dims.map((d, i) => ({ name: d, max: maxVals[i] })), axisName: { color: '#889' } },
    series: [{
      type: 'radar',
      data: schemes.value.map((s: any) => ({
        name: `方案${s.scheme_rank}`,
        value: [s.transport_cost, s.transship_cost, s.time_cost, s.damage_cost, s.total_carbon_kg],
      })),
    }],
  })
}

function renderWaterfallChart() {
  if (!waterfallChart.value || !selectedScheme.value) return
  const chart = echarts.init(waterfallChart.value)
  const s = selectedScheme.value
  const categories = ['运输成本', '换装成本', '时间成本', '货损成本', '惩罚成本', '综合总成本']
  const values = [s.transport_cost, s.transship_cost, s.time_cost, s.damage_cost, s.penalty_cost, s.total_cost]
  chart.setOption({
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: categories, axisLabel: { color: '#889', rotate: 20 } },
    yAxis: { type: 'value', axisLabel: { color: '#889' } },
    series: [{
      type: 'bar', data: values.map((v, i) => ({
        value: v,
        itemStyle: {
          color: i === 5 ? '#f0a500' : ['#5a9adc', '#67c23a', '#e6a23c', '#f56c6c', '#909399'][i],
        },
      })),
      barWidth: '50%',
    }],
  })
}

function renderRouteMapChart() {
  if (!routeMap.value || !selectedScheme.value) return
  const chart = echarts.init(routeMap.value)
  const segments = selectedScheme.value.route_segments || []
  const nodes: any[] = []
  const links: any[] = []
  const nodeSet = new Set<number>()

  segments.forEach((seg: any) => {
    nodeSet.add(seg.from_node_id)
    nodeSet.add(seg.to_node_id)
    links.push({
      source: seg.from_node_name,
      target: seg.to_node_name,
      label: { show: true, formatter: seg.mode_name || seg.mode, color: '#fff', fontSize: 10 },
      lineStyle: { color: seg.mode === 'rail' ? '#409eff' : seg.mode === 'water' ? '#67c23a' : '#e6a23c', width: 2 },
    })
  })

  nodeSet.forEach(id => {
    nodes.push({ name: nodeNames.value[id] || `N${id}`, symbolSize: id === 1 || id === 16 ? 20 : 12 })
  })

  chart.setOption({
    tooltip: {},
    series: [{
      type: 'graph', layout: 'force', roam: true,
      force: { repulsion: 200, edgeLength: [80, 200] },
      data: nodes,
      links: links,
      label: { show: true, color: '#889', fontSize: 10 },
    }],
  })
}

function renderConvergenceChart() {
  if (!convergenceChart.value || convergenceData.value.length === 0) return
  const chart = echarts.init(convergenceChart.value)
  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['最优适应度', '平均适应度'], textStyle: { color: '#889' } },
    xAxis: { type: 'category', data: convergenceData.value.map((d: any) => d.generation), name: '代数', nameTextStyle: { color: '#889' } },
    yAxis: { type: 'value', name: '适应度(元)', nameTextStyle: { color: '#889' }, axisLabel: { color: '#889' } },
    series: [
      { name: '最优适应度', type: 'line', data: convergenceData.value.map((d: any) => d.best_fitness), lineStyle: { color: '#f0a500' }, itemStyle: { color: '#f0a500' }, smooth: true },
      { name: '平均适应度', type: 'line', data: convergenceData.value.map((d: any) => d.avg_fitness), lineStyle: { color: '#5a9adc', type: 'dashed' }, itemStyle: { color: '#5a9adc' }, smooth: true },
    ],
  })
}

function renderSensitivityChart(data: SensitivityResult) {
  if (!sensitivityChart.value || !data) return
  const chart = echarts.init(sensitivityChart.value)
  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['总成本', '总时间'], textStyle: { color: '#889' } },
    xAxis: { type: 'category', data: data.param_values.map(v => v.toFixed(0)), name: data.param_name, nameTextStyle: { color: '#889' } },
    yAxis: [
      { type: 'value', name: '成本(元)', nameTextStyle: { color: '#889' }, axisLabel: { color: '#889' } },
      { type: 'value', name: '时间(h)', nameTextStyle: { color: '#889' }, axisLabel: { color: '#889' } },
    ],
    series: [
      { name: '总成本', type: 'line', data: data.optimal_costs, itemStyle: { color: '#f0a500' }, smooth: true },
      { name: '总时间', type: 'line', yAxisIndex: 1, data: data.optimal_times, itemStyle: { color: '#5a9adc' }, smooth: true },
    ],
  })
}
</script>

<style scoped>
:deep(.best-row) { background: rgba(240, 165, 0, 0.08) !important; }
</style>
