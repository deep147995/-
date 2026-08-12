<template>
  <div class="bulk-optim-page">
    <h2 style="color:var(--color-text-light);margin-bottom:16px;">⚙️ 大宗货物换装枢纽优化</h2>

    <!-- 参数配置 -->
    <div class="card-panel">
      <h3 class="card-title">优化参数配置</h3>
      <el-form :inline="true">
        <el-form-item label="选择订单">
          <el-select v-model="selectedOrderId" placeholder="选择待优化订单" filterable style="width:260px;" @change="onOrderChange">
            <el-option v-for="o in pendingOrders" :key="o.id" :label="`${o.order_no} - ${o.cargo_name} (${o.weight_ton}吨)`" :value="o.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="种群大小">
          <el-input-number v-model="gaParams.pop_size" :min="20" :max="500" style="width:110px;" />
        </el-form-item>
        <el-form-item label="最大代数">
          <el-input-number v-model="gaParams.max_generations" :min="20" :max="500" style="width:110px;" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="optimizing" @click="startOptimize" :disabled="!selectedOrderId">
            {{ optimizing ? '优化中...' : '🚀 开始换装优化' }}
          </el-button>
        </el-form-item>
      </el-form>
      <!-- 订单概要 -->
      <div v-if="currentOrder" style="margin-top:12px;display:flex;gap:24px;flex-wrap:wrap;">
        <span style="color:var(--color-text-muted);">货物: <b style="color:var(--color-accent);">{{ currentOrder.cargo_name }}</b></span>
        <span style="color:var(--color-text-muted);">类型: <b style="color:var(--color-accent);">{{ currentOrder.commodity_type }}</b></span>
        <span style="color:var(--color-text-muted);">重量: <b style="color:var(--color-accent);">{{ currentOrder.weight_ton }}吨</b></span>
        <span style="color:var(--color-text-muted);">批次: <b style="color:var(--color-accent);">{{ currentOrder.batch_size_ton }}吨/批</b></span>
        <span style="color:var(--color-text-muted);">换装上限: <b style="color:var(--color-accent);">{{ currentOrder.transship_limit }}次</b></span>
      </div>
    </div>

    <!-- 优化进度 -->
    <div v-if="taskStatus" class="card-panel">
      <h3 class="card-title">优化进度</h3>
      <el-progress :percentage="taskStatus.progress" :status="taskStatus.status === 'failed' ? 'exception' : taskStatus.status === 'completed' ? 'success' : undefined" />
      <p style="color:var(--color-text-muted);margin-top:8px;">
        代数: {{ taskStatus.current_gen }} / {{ taskStatus.total_generations }} | {{ taskStatus.message }}
        <span v-if="taskStatus.best_fitness"> | 最优适应度: {{ taskStatus.best_fitness.toFixed(2) }}</span>
      </p>
    </div>

    <!-- 优化结果 -->
    <div v-if="results.length > 0">
      <h3 class="card-title" style="margin-top:20px;">📊 换装方案</h3>
      <div class="card-panel" v-for="r in results" :key="r.id" style="margin-bottom:16px;">
        <div style="display:flex;align-items:center;gap:12px;margin-bottom:12px;">
          <el-tag type="warning" size="large">方案 {{ r.scheme_rank }}</el-tag>
          <span style="color:var(--color-accent);font-size:18px;font-weight:700;">¥{{ r.total_cost.toFixed(0) }}</span>
          <span style="color:var(--color-text-muted);">总成本</span>
          <el-divider direction="vertical" />
          <span style="color:var(--color-text-muted);">运输: ¥{{ r.transport_cost.toFixed(0) }}</span>
          <span style="color:var(--color-text-muted);">换装: ¥{{ r.transship_cost.toFixed(0) }}</span>
          <span style="color:var(--color-text-muted);">换装次数: {{ r.transship_count }}次</span>
          <span style="color:var(--color-text-muted);">耗时: {{ r.total_time_h.toFixed(1) }}h</span>
        </div>
        <!-- 路径展示 -->
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
          <template v-for="(nodeId, idx) in r.route_sequence" :key="idx">
            <el-tag type="info" size="small" effect="dark">N{{ String(nodeId).padStart(2, '0') }}</el-tag>
            <span v-if="idx < r.mode_sequence.length" style="color:var(--color-text-muted);font-size:12px;">
              —{{ getModeLabel(r.mode_sequence[idx]) }}→
            </span>
          </template>
        </div>
        <!-- 换装枢纽利用率 -->
        <div v-if="r.hub_utilization && Object.keys(r.hub_utilization).length > 0" style="margin-top:8px;">
          <span style="color:var(--color-text-muted);font-size:12px;">换装枢纽利用: </span>
          <el-tag v-for="(count, hubId) in r.hub_utilization" :key="hubId" size="small" type="warning" effect="plain" style="margin-right:4px;">
            N{{ String(hubId).padStart(2, '0') }}: {{ count }}次
          </el-tag>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { bulkOrderApi, bulkOptimApi } from '@/api'

const route = useRoute()
const selectedOrderId = ref<number | null>(null)
const pendingOrders = ref<any[]>([])
const currentOrder = ref<any>(null)
const results = ref<any[]>([])
const optimizing = ref(false)
const taskStatus = ref<any>(null)
let pollTimer: any = null

const gaParams = ref({ pop_size: 80, max_generations: 150, crossover_rate: 0.8, mutation_rate: 0.15 })

function getModeLabel(mode: string) {
  const map: Record<string, string> = { road: '公路', rail: '铁路', waterway: '水运' }
  return map[mode] || mode
}

onMounted(async () => {
  try { pendingOrders.value = (await bulkOrderApi.pool()) as any || [] } catch (e) { /* ignore */ }
  const orderId = route.query.orderId
  if (orderId) {
    selectedOrderId.value = Number(orderId)
    await onOrderChange(Number(orderId))
    await loadResults(Number(orderId))
  }
})

onUnmounted(() => { if (pollTimer) clearInterval(pollTimer) })

async function onOrderChange(id: number) {
  try { currentOrder.value = await bulkOrderApi.get(id) } catch (e) { currentOrder.value = null }
}

async function loadResults(orderId: number) {
  try { results.value = (await bulkOptimApi.results(orderId)) as any || [] } catch (e) { results.value = [] }
}

async function startOptimize() {
  if (!selectedOrderId.value) return
  optimizing.value = true; results.value = []
  try {
    const task: any = await bulkOptimApi.single({ order_id: selectedOrderId.value, ga_params: gaParams.value })
    taskStatus.value = task
    pollTimer = setInterval(async () => {
      try {
        const status: any = await bulkOptimApi.taskStatus(task.task_id)
        taskStatus.value = status
        if (status.status === 'completed' || status.status === 'failed') {
          clearInterval(pollTimer)
          optimizing.value = false
          if (status.status === 'completed') {
            ElMessage.success('换装优化完成！')
            await loadResults(selectedOrderId.value!)
          } else {
            ElMessage.error('优化失败: ' + status.message)
          }
        }
      } catch { clearInterval(pollTimer); optimizing.value = false }
    }, 500)
  } catch (e) { optimizing.value = false; ElMessage.error('启动优化失败') }
}
</script>
