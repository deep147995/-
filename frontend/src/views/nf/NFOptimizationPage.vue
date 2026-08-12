<template>
  <div class="nf-optim-page">
    <h2 style="color:var(--color-text-light);margin-bottom:16px;">🧬 有色金属路径优化</h2>

    <div class="card-panel">
      <h3 class="card-title">优化参数配置</h3>
      <el-form :inline="true">
        <el-form-item label="选择订单">
          <el-select v-model="selectedOrderId" placeholder="选择待优化订单" filterable style="width:300px;" @change="onOrderChange">
            <el-option v-for="o in pendingOrders" :key="o.id" :label="`${o.order_no} - ${o.cargo_name} (${o.weight_ton}吨, ¥${o.value_per_ton}/吨)`" :value="o.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="种群">
          <el-input-number v-model="gaParams.pop_size" :min="20" :max="500" style="width:100px;" />
        </el-form-item>
        <el-form-item label="代数">
          <el-input-number v-model="gaParams.max_generations" :min="20" :max="500" style="width:100px;" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="optimizing" @click="startOptimize" :disabled="!selectedOrderId">
            {{ optimizing ? '优化中...' : '🚀 开始路径优化' }}
          </el-button>
        </el-form-item>
      </el-form>
      <div v-if="currentOrder" style="margin-top:12px;display:flex;gap:24px;flex-wrap:wrap;">
        <span style="color:var(--color-text-muted);">货物: <b style="color:var(--color-accent);">{{ currentOrder.cargo_name }}</b></span>
        <span style="color:var(--color-text-muted);">重量: <b style="color:var(--color-accent);">{{ currentOrder.weight_ton }}吨</b></span>
        <span style="color:var(--color-text-muted);">货值: <b style="color:var(--color-accent);">¥{{ currentOrder.value_per_ton }}/吨</b></span>
        <span style="color:var(--color-text-muted);">时效: <b style="color:var(--color-accent);">{{ currentOrder.time_window_h }}h</b></span>
      </div>
    </div>

    <div v-if="taskStatus" class="card-panel">
      <h3 class="card-title">优化进度</h3>
      <el-progress :percentage="taskStatus.progress" :status="taskStatus.status === 'failed' ? 'exception' : taskStatus.status === 'completed' ? 'success' : undefined" />
      <p style="color:var(--color-text-muted);margin-top:8px;">
        代数: {{ taskStatus.current_gen }} / {{ taskStatus.total_generations }} | {{ taskStatus.message }}
        <span v-if="taskStatus.best_fitness"> | 最优适应度: {{ taskStatus.best_fitness.toFixed(2) }}</span>
      </p>
    </div>

    <div v-if="results.length > 0" style="margin-top:20px;">
      <!-- 标签页 -->
      <el-tabs v-model="activeTab" type="border-card">
        <el-tab-pane label="方案总览" name="overview">
          <el-table :data="results" stripe size="small">
            <el-table-column prop="scheme_rank" label="排名" width="60" />
            <el-table-column label="路径" min-width="300">
              <template #default="{ row }">
                <template v-for="(nid, i) in row.route_sequence" :key="i">
                  <el-tag size="small" type="info">N{{ String(nid).padStart(2, '0') }}</el-tag>
                  <span v-if="i < row.mode_sequence.length" style="color:var(--color-text-muted);font-size:11px;"> → </span>
                </template>
              </template>
            </el-table-column>
            <el-table-column label="运输方式" width="200">
              <template #default="{ row }">
                <el-tag v-for="(m, i) in row.mode_sequence" :key="i" size="small" :type="m === 'road' ? 'warning' : m === 'rail' ? '' : 'success'" style="margin-right:4px;">
                  {{ modeLabel(m) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="total_cost" label="总成本(¥)" width="110" :formatter="(r:any) => r.total_cost.toFixed(0)" />
            <el-table-column prop="total_time_h" label="耗时(h)" width="80" :formatter="(r:any) => r.total_time_h.toFixed(1)" />
            <el-table-column prop="total_carbon_kg" label="碳排放(kg)" width="110" :formatter="(r:any) => r.total_carbon_kg.toFixed(0)" />
          </el-table>
        </el-tab-pane>

        <el-tab-pane label="成本拆解" name="cost">
          <div v-for="r in results" :key="'c'+r.id" class="card-panel" style="margin-bottom:12px;">
            <el-tag type="warning" size="large" style="margin-bottom:12px;">方案 {{ r.scheme_rank }}</el-tag>
            <div style="display:flex;gap:20px;flex-wrap:wrap;">
              <div class="kpi-card" style="flex:1;min-width:120px;">
                <div class="kpi-value">¥{{ r.transport_cost.toFixed(0) }}</div>
                <div class="kpi-label">运输成本</div>
              </div>
              <div class="kpi-card" style="flex:1;min-width:120px;">
                <div class="kpi-value">¥{{ r.transship_cost.toFixed(0) }}</div>
                <div class="kpi-label">换装成本</div>
              </div>
              <div class="kpi-card" style="flex:1;min-width:120px;">
                <div class="kpi-value">¥{{ (r.time_cost || 0).toFixed(0) }}</div>
                <div class="kpi-label">时间成本</div>
              </div>
              <div class="kpi-card" style="flex:1;min-width:120px;">
                <div class="kpi-value">¥{{ (r.damage_cost || 0).toFixed(0) }}</div>
                <div class="kpi-label">货损成本</div>
              </div>
              <div class="kpi-card" style="flex:1;min-width:120px;">
                <div class="kpi-value" style="color:var(--color-danger);">¥{{ (r.penalty_cost || 0).toFixed(0) }}</div>
                <div class="kpi-label">惩罚成本</div>
              </div>
            </div>
          </div>
        </el-tab-pane>

        <el-tab-pane label="收敛曲线" name="convergence">
          <div v-for="r in results" :key="'g'+r.id" class="card-panel" style="margin-bottom:12px;">
            <el-tag type="warning" size="large" style="margin-bottom:8px;">方案 {{ r.scheme_rank }} GA收敛</el-tag>
            <div v-if="r.convergence_data && r.convergence_data.length > 0" style="padding:10px;">
              <div style="display:flex;gap:12px;margin-bottom:8px;">
                <span style="color:var(--color-text-muted);">初始适应度: {{ r.convergence_data[0]?.best_fitness?.toFixed(2) || 'N/A' }}</span>
                <span style="color:var(--color-success);">最终适应度: {{ r.convergence_data[r.convergence_data.length-1]?.best_fitness?.toFixed(2) || 'N/A' }}</span>
                <span style="color:var(--color-text-muted);">代数: {{ r.convergence_data.length }}</span>
              </div>
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { nfOrderApi, nfOptimApi } from '@/api'

const route = useRoute()
const selectedOrderId = ref<number | null>(null)
const pendingOrders = ref<any[]>([])
const currentOrder = ref<any>(null)
const results = ref<any[]>([])
const optimizing = ref(false)
const taskStatus = ref<any>(null)
const activeTab = ref('overview')
let pollTimer: any = null

const gaParams = ref({ pop_size: 100, max_generations: 200, crossover_rate: 0.8, mutation_rate: 0.15 })

function modeLabel(m: string) { return { road: '公路', rail: '铁路', waterway: '水运' }[m] || m }

onMounted(async () => {
  try { pendingOrders.value = (await nfOrderApi.pool()) as any || [] } catch (e) { /* ignore */ }
  const orderId = route.query.orderId
  if (orderId) {
    selectedOrderId.value = Number(orderId)
    await onOrderChange(Number(orderId))
    await loadResults(Number(orderId))
  }
})

onUnmounted(() => { if (pollTimer) clearInterval(pollTimer) })

async function onOrderChange(id: number) {
  try { currentOrder.value = await nfOrderApi.get(id) } catch (e) { currentOrder.value = null }
}

async function loadResults(orderId: number) {
  try { results.value = (await nfOptimApi.results(orderId)) as any || [] } catch (e) { results.value = [] }
}

async function startOptimize() {
  if (!selectedOrderId.value) return
  optimizing.value = true; results.value = []
  try {
    const task: any = await nfOptimApi.single({ order_id: selectedOrderId.value, ga_params: gaParams.value })
    taskStatus.value = task
    pollTimer = setInterval(async () => {
      try {
        const status: any = await nfOptimApi.taskStatus(task.task_id)
        taskStatus.value = status
        if (status.status === 'completed' || status.status === 'failed') {
          clearInterval(pollTimer)
          optimizing.value = false
          if (status.status === 'completed') {
            ElMessage.success('路径优化完成！')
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

<style scoped>
.kpi-card { text-align: center; padding: 12px; background: var(--color-bg-sidebar); border-radius: 8px; }
.kpi-value { font-size: 22px; font-weight: 700; color: var(--color-accent); }
.kpi-label { font-size: 12px; color: var(--color-text-muted); margin-top: 4px; }
</style>
