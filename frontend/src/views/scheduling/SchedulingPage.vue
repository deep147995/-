<template>
  <div class="scheduling-page">
    <h2 style="color:var(--color-text-light);margin-bottom:16px;">🔗 多批次协同调度</h2>

    <el-row :gutter="16">
      <el-col :span="14">
        <div class="card-panel">
          <div class="card-title">📦 订单池</div>
          <el-table :data="poolOrders" size="small" stripe @selection-change="onSelectionChange" ref="tableRef">
            <el-table-column type="selection" width="45" />
            <el-table-column prop="order_no" label="订单号" width="150" />
            <el-table-column prop="cargo_name" label="货物" width="100" />
            <el-table-column prop="origin_name" label="起点" width="140" />
            <el-table-column prop="destination_name" label="终点" width="140" />
            <el-table-column prop="weight_ton" label="重量(吨)" width="80" />
            <el-table-column prop="time_window_h" label="时效(h)" width="80" />
          </el-table>
          <div style="margin-top:12px;">
            <el-button type="primary" @click="jointOptimize" :disabled="selectedOrders.length < 2" :loading="isRunning">
              联合调度优化 (已选 {{ selectedOrders.length }} 个订单)
            </el-button>
            <el-button @click="loadPool">刷新订单池</el-button>
          </div>
          <div v-if="isRunning" class="pulse" style="margin-top:8px;padding:12px;text-align:center;background:rgba(240,165,0,0.1);border-radius:8px;">
            <el-progress :percentage="Math.round(taskProgress * 100)" :color="'#f0a500'" />
            <span style="color:var(--color-text-muted);margin-left:8px;">{{ taskMessage }}</span>
          </div>
        </div>
      </el-col>

      <el-col :span="10">
        <div class="card-panel">
          <div class="card-title">🚛 运力资源看板</div>
          <div ref="capacityChart" style="height:180px;"></div>
          <div v-for="(data, mode) in capacityData" :key="mode" style="margin-bottom:8px;">
            <div style="display:flex;justify-content:space-between;font-size:13px;">
              <span>{{ String(mode) === 'road' ? '🚚公路' : String(mode) === 'rail' ? '🚂铁路' : '🚢水路' }}</span>
              <span>{{ (data as any).used?.toFixed(0) }} / {{ (data as any).total?.toFixed(0) }}</span>
            </div>
            <el-progress :percentage="(data as any).utilization_pct || 0" :color="(data as any).utilization_pct > 80 ? '#f44336' : (data as any).utilization_pct > 60 ? '#ff9800' : '#00c853'" :stroke-width="14" />
          </div>
        </div>

        <div class="card-panel" v-if="jointResults.length > 0">
          <div class="card-title">📊 联合优化结果</div>
          <div v-for="r in jointResults" :key="r.id" style="padding:8px;border-bottom:1px solid var(--color-border);">
            <div style="display:flex;justify-content:space-between;">
              <span>订单#{{ r.order_id }}</span>
              <strong style="color:var(--color-accent);">¥{{ r.total_cost?.toLocaleString() }}</strong>
            </div>
            <div style="font-size:11px;color:var(--color-text-muted);">{{ r.mode_sequence?.join(' → ') }} | {{ r.total_time_h }}h | {{ r.total_carbon_kg }}kg CO₂</div>
          </div>
          <div style="margin-top:8px;text-align:center;">
            <strong style="color:var(--color-accent);">拼单总节省: ¥{{ totalSaved.toLocaleString() }}</strong>
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import { orderApi, optimApi, dashApi } from '@/api'

const poolOrders = ref<any[]>([])
const selectedOrders = ref<any[]>([])
const isRunning = ref(false)
const taskProgress = ref(0)
const taskMessage = ref('')
const jointResults = ref<any[]>([])
const totalSaved = ref(0)
const capacityData = ref<any>({})
const capacityChart = ref<HTMLElement>()

onMounted(() => { loadPool(); loadCapacity() })

async function loadPool() {
  try {
    const list: any = await orderApi.pool()
    poolOrders.value = Array.isArray(list) ? list : []
  } catch (e) { /* ignore */ }
}

async function loadCapacity() {
  try {
    const data: any = await dashApi.capacity()
    capacityData.value = data.by_mode || {}
    await nextTick()
    if (capacityChart.value) {
      const chart = echarts.init(capacityChart.value)
      const modes = capacityData.value
      chart.setOption({
        tooltip: { trigger: 'axis' },
        xAxis: { type: 'category', data: ['公路', '铁路', '水路'], axisLabel: { color: '#889' } },
        yAxis: { type: 'value', name: '利用率%', axisLabel: { color: '#889' } },
        series: [{
          type: 'bar',
          data: [
            { value: modes.road?.utilization_pct || 0, itemStyle: { color: '#e6a23c' } },
            { value: modes.rail?.utilization_pct || 0, itemStyle: { color: '#409eff' } },
            { value: modes.waterway?.utilization_pct || 0, itemStyle: { color: '#67c23a' } },
          ],
        }],
      })
    }
  } catch (e) { /* ignore */ }
}

function onSelectionChange(rows: any[]) { selectedOrders.value = rows }

async function jointOptimize() {
  if (selectedOrders.value.length < 2) { ElMessage.warning('请至少选择2个订单'); return }
  isRunning.value = true
  taskProgress.value = 0
  taskMessage.value = '提交联合调度...'

  try {
    const res: any = await optimApi.joint({
      order_ids: selectedOrders.value.map(o => o.id),
    })
    const taskId = res.task_id

    // 轮询
    const poller = setInterval(async () => {
      try {
        const status: any = await optimApi.taskStatus(taskId)
        taskProgress.value = status.progress || 0
        taskMessage.value = status.message || ''
        if (status.status === 'completed') {
          clearInterval(poller)
          isRunning.value = false
          ElMessage.success('联合调度完成！')

          // 加载联合结果
          const allResults: any[] = []
          for (const o of selectedOrders.value) {
            try {
              const r: any = await optimApi.results(o.id)
              if (Array.isArray(r)) allResults.push(...r)
            } catch (e) { /* continue */ }
          }
          jointResults.value = allResults
          totalSaved.value = allResults.reduce((s: number, r: any) => s + Math.max(0, (r.total_distance_km || 0) * 0.85 * 100 - (r.total_cost || 0)), 0)
        } else if (status.status === 'failed') {
          clearInterval(poller)
          isRunning.value = false
          ElMessage.error(status.message)
        }
      } catch (e) { /* continue */ }
    }, 500)
  } catch (e) { isRunning.value = false }
}
</script>
