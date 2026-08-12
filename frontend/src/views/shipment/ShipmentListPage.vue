<template>
  <div class="shipment-list-page">
    <div class="page-header">
      <h2>运输订单管理</h2>
      <p class="page-subtitle">管理您承接的运输订单，实时更新运输状态</p>
    </div>

    <!-- 统计卡片 -->
    <el-row :gutter="16" style="margin-bottom:20px;">
      <el-col :span="6" v-for="stat in stats" :key="stat.label">
        <div class="stat-mini-card" :style="{ borderTopColor: stat.color }">
          <div class="stat-num">{{ stat.count }}</div>
          <div class="stat-label">{{ stat.label }}</div>
        </div>
      </el-col>
    </el-row>

    <el-tabs v-model="activeTab" @tab-change="fetchList">
      <el-tab-pane label="全部订单" name="" />
      <el-tab-pane label="⏳ 待发运" name="pending" />
      <el-tab-pane label="🔍 审核中" name="pending_review" />
      <el-tab-pane label="🚚 运输中" name="in_transit" />
      <el-tab-pane label="✅ 已送达" name="delivered" />
    </el-tabs>

    <el-table :data="shipments" v-loading="loading" stripe style="margin-top:12px;">
      <el-table-column prop="shipment_no" label="运输单号" width="200" />
      <el-table-column label="货物" width="120">
        <template #default="{ row }">
          {{ getCargoName(row) }}
        </template>
      </el-table-column>
      <el-table-column label="路线" min-width="180">
        <template #default="{ row }">
          <span style="font-size:13px;">{{ getRouteSummary(row) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="总费用" width="110">
        <template #default="{ row }">¥{{ (row.total_cost || 0).toLocaleString() }}</template>
      </el-table-column>
      <el-table-column label="状态" width="100" align="center">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small" effect="light">
            {{ statusLabel(row.status) }}
          </el-tag>
          <el-tag v-if="row.need_approval && row.status === 'pending_review'" type="warning" size="small" effect="dark" style="margin-left:4px;">
            待审
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="更新时间" width="160">
        <template #default="{ row }">{{ formatDate(row.updated_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="240" fixed="right">
        <template #default="{ row }">
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <!-- 待发运 → 开始运输 -->
            <el-button
              v-if="row.status === 'pending'"
              type="primary" size="small"
              @click="openQuickUpdate(row, 'loaded')"
            >
              🚚 开始运输
            </el-button>

            <!-- 运输中 → 状态更新 -->
            <template v-if="row.status === 'in_transit'">
              <el-button
                type="warning" size="small"
                @click="openQuickUpdate(row, 'arrived')"
              >
                📍 到达节点
              </el-button>
              <el-button
                type="success" size="small"
                @click="openQuickUpdate(row, 'unloaded')"
              >
                ✅ 确认送达
              </el-button>
            </template>

            <!-- 异常报告（所有进行中状态） -->
            <el-button
              v-if="row.status === 'in_transit'"
              size="small"
              @click="openQuickUpdate(row, 'exception')"
            >
              ⚠️ 异常
            </el-button>

            <el-button size="small" @click="$router.push(`/shipments/${row.id}`)">
              详情
            </el-button>
          </div>
        </template>
      </el-table-column>
    </el-table>

    <el-empty v-if="!loading && shipments.length === 0" description="暂无运输订单">
      <template #description>
        <p>暂无运输订单</p>
        <p style="font-size:12px;color:var(--color-text-muted);margin-top:4px;">
          前往 <el-link type="primary" @click="$router.push('/quote-hall')">询价大厅</el-link> 承接更多订单
        </p>
      </template>
    </el-empty>

    <!-- 快捷状态更新弹窗 -->
    <el-dialog
      v-model="quickDialog.visible"
      :title="quickDialog.title"
      width="480px"
      :close-on-click-modal="false"
      destroy-on-close
    >
      <el-form :model="quickDialog.form" label-width="90px" size="default">
        <el-form-item label="运输单号">
          <el-input :model-value="quickDialog.shipment?.shipment_no" disabled />
        </el-form-item>
        <el-form-item label="当前状态">
          <el-tag :type="statusType(quickDialog.shipment?.status || '')" size="default">
            {{ statusLabel(quickDialog.shipment?.status || '') }}
          </el-tag>
        </el-form-item>
        <el-form-item label="事件类型" required>
          <el-select v-model="quickDialog.form.event_type" style="width:100%;">
            <el-option label="🚚 已装车/船，开始运输" value="loaded" />
            <el-option label="📤 已从节点发出" value="departed" />
            <el-option label="📥 已到达节点" value="arrived" />
            <el-option label="🔄 换装中转中" value="transshipping" />
            <el-option label="✅ 已卸货，确认送达" value="unloaded" />
            <el-option label="⚠️ 异常/延误报告" value="exception" />
          </el-select>
        </el-form-item>
        <el-form-item label="位置/节点" required>
          <el-input
            v-model="quickDialog.form.location"
            placeholder="如：长沙霞凝港、岳阳城陵矶港"
          />
        </el-form-item>
        <el-form-item label="补充说明">
          <el-input
            v-model="quickDialog.form.note"
            type="textarea"
            :rows="2"
            placeholder="选填：描述当前运输情况（如延误原因）"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="quickDialog.visible = false">取消</el-button>
        <el-button type="primary" :loading="quickDialog.loading" @click="submitQuickUpdate">
          确认更新
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { shipmentApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import type { ShipmentItem } from '@/types'

const auth = useAuthStore()
const loading = ref(false)
const shipments = ref<ShipmentItem[]>([])
const activeTab = ref('')

// 统计
const stats = computed(() => {
  const all = shipments.value
  return [
    { label: '全部订单', count: all.length, color: '#1A73E8' },
    { label: '待发运', count: all.filter(s => s.status === 'pending').length, color: '#5F6368' },
    { label: '运输中', count: all.filter(s => s.status === 'in_transit').length, color: '#F4B400' },
    { label: '已送达', count: all.filter(s => s.status === 'delivered' || s.status === 'completed').length, color: '#0F9D58' },
  ]
})

// 快捷更新弹窗
const quickDialog = reactive({
  visible: false,
  title: '',
  loading: false,
  shipment: null as ShipmentItem | null,
  form: {
    event_type: 'loaded',
    location: '',
    note: '',
  },
})

onMounted(() => { fetchList() })

async function fetchList() {
  loading.value = true
  try {
    const params: any = {}
    if (activeTab.value) params.status = activeTab.value
    const res: any = await shipmentApi.list(params)
    shipments.value = Array.isArray(res) ? res : (res?.items || res?.data || [])
  } catch { /* ignore */ }
  finally { loading.value = false }
}

function openQuickUpdate(row: ShipmentItem, defaultEvent: string) {
  quickDialog.shipment = row
  quickDialog.form.event_type = defaultEvent
  quickDialog.form.location = ''
  quickDialog.form.note = ''

  const titles: Record<string, string> = {
    loaded: '🚚 开始运输',
    departed: '📤 发运确认',
    arrived: '📥 到达确认',
    transshipping: '🔄 换装中转',
    unloaded: '✅ 确认送达',
    exception: '⚠️ 异常报告',
  }
  quickDialog.title = titles[defaultEvent] || '状态更新'
  quickDialog.visible = true
}

async function submitQuickUpdate() {
  if (!quickDialog.shipment) return
  if (!quickDialog.form.location.trim()) {
    ElMessage.warning('请填写位置/节点信息')
    return
  }
  quickDialog.loading = true
  try {
    await shipmentApi.pushEvent(quickDialog.shipment.id, {
      event_type: quickDialog.form.event_type,
      location: quickDialog.form.location,
      note: quickDialog.form.note,
      node_name: quickDialog.form.location,
    })
    ElMessage.success('状态更新成功！')
    quickDialog.visible = false
    await fetchList()
  } catch { /* ignore */ }
  finally { quickDialog.loading = false }
}

function getCargoName(row: ShipmentItem): string {
  const info = row.cargo_info
  if (typeof info === 'object' && info?.cargo_name) return info.cargo_name
  return '-'
}

function getRouteSummary(row: ShipmentItem): string {
  const info = row.route_info
  if (typeof info === 'object') {
    const names = info.path_names || info.mode_labels || []
    if (Array.isArray(names) && names.length) {
      return names.join(' → ')
    }
    const origin = info.origin_city || ''
    const dest = info.dest_city || ''
    if (origin && dest) return `${origin} → ${dest}`
  }
  return '-'
}

function statusType(s: string) {
  const m: Record<string, string> = {
    pending: 'info', pending_review: 'warning', review_rejected: 'danger',
    in_transit: '', delivered: 'success', completed: 'success', cancelled: 'info',
  }
  return m[s] || 'info'
}

function statusLabel(s: string) {
  const m: Record<string, string> = {
    pending: '待发运', pending_review: '审核中', review_rejected: '审核驳回',
    in_transit: '运输中', delivered: '已送达', completed: '已完成', cancelled: '已取消',
  }
  return m[s] || s
}

function formatDate(d: string) {
  if (!d) return ''
  return new Date(d).toLocaleString('zh-CN')
}
</script>

<style scoped lang="scss">
.shipment-list-page {
  max-width: 1300px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 8px;
  h2 { font-size: 22px; font-weight: 700; color: var(--color-text); }
  .page-subtitle {
    font-size: 13px;
    color: var(--color-text-secondary);
    margin-top: 4px;
  }
}

.stat-mini-card {
  background: var(--color-bg-card);
  border: 1px solid var(--color-border-light);
  border-top: 3px solid #ccc;
  border-radius: 10px;
  padding: 16px 20px;
  text-align: center;
  transition: box-shadow 0.2s;
  &:hover { box-shadow: 0 2px 12px rgba(0,0,0,0.06); }
  .stat-num { font-size: 28px; font-weight: 700; color: var(--color-text); }
  .stat-label { font-size: 13px; color: var(--color-text-secondary); margin-top: 4px; }
}
</style>
