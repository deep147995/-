<template>
  <div class="tracking-page">
    <div class="tracking-card">
      <h1 style="text-align:center;font-size:24px;margin-bottom:4px;">订单追踪</h1>
      <p style="text-align:center;color:var(--color-text-secondary);margin-bottom:24px;">
        输入运输单号，实时查询运输状态与位置
      </p>

      <div class="search-area">
        <el-input v-model="shipmentNo" placeholder="请输入运输单号，如 SHP20240101..." size="large" clearable
                  @keyup.enter="doTrack" style="width:400px;" />
        <el-button type="primary" size="large" :loading="tracking" @click="doTrack" style="margin-left:12px;">
          查询
        </el-button>
      </div>

      <div v-if="shipment" style="margin-top:32px; text-align:left;">
        <!-- 状态横幅 -->
        <div class="track-status-bar" :class="'bar-' + shipment.status">
          <span class="bar-icon">{{ statusIcon }}</span>
          <span class="bar-text">{{ statusLabel(shipment.status) }}</span>
          <span class="bar-no">单号：{{ shipment.shipment_no }}</span>
        </div>

        <el-row :gutter="20" style="margin-top:20px;">
          <!-- 基本信息 -->
          <el-col :span="12">
            <el-descriptions :column="1" border size="default">
              <el-descriptions-item label="运输单号">{{ shipment.shipment_no }}</el-descriptions-item>
              <el-descriptions-item label="托运方">{{ shipment.shipper_name || '-' }}</el-descriptions-item>
              <el-descriptions-item label="承运方">{{ shipment.carrier_name || '-' }}</el-descriptions-item>
              <el-descriptions-item label="总费用">¥{{ (shipment.total_cost || 0).toLocaleString() }}</el-descriptions-item>
              <el-descriptions-item label="更新时间">{{ formatDate(shipment.updated_at) }}</el-descriptions-item>
            </el-descriptions>
          </el-col>

          <!-- 货物信息 -->
          <el-col :span="12">
            <div class="card-panel" v-if="hasCargo">
              <div class="card-title">货物信息</div>
              <p><strong>货物：</strong>{{ cargoName }}</p>
              <p><strong>重量：</strong>{{ cargoWeight }} 吨</p>
              <p v-if="routeSummary"><strong>路线：</strong>{{ routeSummary }}</p>
            </div>
          </el-col>
        </el-row>

        <!-- 🗺️ 地图视图 -->
        <div style="margin-top:20px;">
          <div class="card-title">🗺️ 运输位置地图</div>
          <ShipmentMap
            :route-nodes="mapNodes"
            :path-names="pathNames"
            :events="shipment.events"
            :current-status="shipment.status"
          />
        </div>

        <!-- 时间线 -->
        <div style="margin-top:20px;">
          <div class="card-title">📋 运输时间线</div>
          <el-timeline v-if="shipment.events?.length">
            <el-timeline-item
              v-for="evt in shipment.events"
              :key="evt.id"
              :timestamp="formatDate(evt.timestamp)"
              placement="top"
              :color="getColor(evt.event_type)"
            >
              <strong>{{ evt.node_name || evt.location }}</strong>
              <el-tag size="small" style="margin-left:8px;">{{ evt.label }}</el-tag>
              <div v-if="evt.note" style="color:var(--color-text-secondary);margin-top:4px;">{{ evt.note }}</div>
            </el-timeline-item>
          </el-timeline>
          <el-empty v-else description="暂无追踪记录" :image-size="50" />
        </div>
      </div>

      <el-empty v-if="!tracking && !shipment && searched" description="未找到该运输单号" style="margin-top:24px;">
        <template #description>
          <p>未找到该运输单号</p>
          <p style="font-size:12px;color:var(--color-text-muted);">请确认单号是否正确</p>
        </template>
      </el-empty>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { shipmentApi, nodeApi } from '@/api'
import ShipmentMap from '@/components/map/ShipmentMap.vue'
import type { ShipmentItem } from '@/types'

const shipmentNo = ref('')
const tracking = ref(false)
const searched = ref(false)
const shipment = ref<ShipmentItem | null>(null)

// 地图相关
const mapNodes = ref<Array<{ id: number; name: string; lat: number; lng: number }>>([])
const pathNames = ref<string[]>([])

const hasCargo = computed(() => {
  const info = shipment.value?.cargo_info
  return info && typeof info === 'object' && (info.cargo_name || info.weight_ton)
})
const cargoName = computed(() => {
  const info = shipment.value?.cargo_info
  return typeof info === 'object' ? (info.cargo_name || '-') : '-'
})
const cargoWeight = computed(() => {
  const info = shipment.value?.cargo_info
  return typeof info === 'object' ? (info.weight_ton || '-') : '-'
})
const routeSummary = computed(() => {
  const info = shipment.value?.route_info
  if (typeof info === 'object' && Array.isArray(info.path_names)) {
    return info.path_names.join(' → ')
  }
  return ''
})

const statusIcon = computed(() => {
  const m: Record<string, string> = {
    pending: '📋', in_transit: '🚚', delivered: '✅', completed: '✅', cancelled: '❌',
  }
  return m[shipment.value?.status || ''] || '📋'
})

// 当 shipment 变化时加载地图节点
watch(() => shipment.value, async (val) => {
  if (!val) {
    mapNodes.value = []
    pathNames.value = []
    return
  }
  const info = val.route_info
  if (typeof info === 'object') {
    const names = info.path_names || []
    pathNames.value = names
    // 尝试从节点API获取坐标
    if (names.length > 0) {
      try {
        const allNodes: any = await nodeApi.list({})
        const nodesArr = Array.isArray(allNodes) ? allNodes : (allNodes?.data || allNodes?.items || [])
        mapNodes.value = names
          .map((name: string) => {
            const found = nodesArr.find((n: any) =>
              n.name === name || n.name.includes(name) || name.includes(n.name)
            )
              return found
                ? { id: found.id, name: found.name, lat: found.lat, lng: found.lng }
                : null
            })
            .filter(Boolean) as any[]
      } catch { /* ignore */ }
    }
  }
})

async function doTrack() {
  if (!shipmentNo.value.trim()) return
  tracking.value = true
  searched.value = true
  shipment.value = null
  mapNodes.value = []
  pathNames.value = []
  try {
    const res: any = await shipmentApi.track(shipmentNo.value.trim())
    shipment.value = res
  } catch { /* ignore */ }
  finally { tracking.value = false }
}

function statusLabel(s: string) {
  const m: Record<string, string> = { pending: '待发运', in_transit: '运输中', delivered: '已送达', completed: '已完成' }
  return m[s] || s
}

function getColor(t: string) {
  const m: Record<string, string> = {
    loaded: '#1A73E8', departed: '#1A73E8', arrived: '#0F9D58',
    transshipping: '#F4B400', unloaded: '#0F9D58', exception: '#DB4437',
  }
  return m[t] || '#1A73E8'
}

function formatDate(d: string) {
  if (!d) return ''
  return new Date(d).toLocaleString('zh-CN')
}
</script>

<style scoped lang="scss">
.tracking-page {
  display: flex;
  justify-content: center;
  align-items: flex-start;
  min-height: 100vh;
  padding-top: 40px;
  padding-bottom: 60px;
  background: linear-gradient(135deg, #F5F7FA 0%, #E8F0FE 100%);
}

.tracking-card {
  background: #FFFFFF;
  border-radius: 16px;
  padding: 40px;
  width: 960px;
  max-width: 95vw;
  box-shadow: 0 4px 24px rgba(0,0,0,0.06);
}

.search-area {
  display: flex;
  justify-content: center;
  align-items: center;
}

.track-status-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px 20px;
  border-radius: 10px;
  color: #fff;
  font-weight: 600;

  &.bar-pending { background: linear-gradient(135deg, #5F6368, #80868B); }
  &.bar-in_transit { background: linear-gradient(135deg, #F4B400, #F9A825); }
  &.bar-delivered, &.bar-completed { background: linear-gradient(135deg, #0F9D58, #34A853); }
  &.bar-cancelled { background: linear-gradient(135deg, #DB4437, #EA4335); }

  .bar-icon { font-size: 24px; }
  .bar-text { font-size: 18px; flex: 1; }
  .bar-no { font-size: 13px; opacity: 0.85; }
}

.card-panel {
  background: var(--color-bg-card);
  border: 1px solid var(--color-border-light);
  border-radius: 10px;
  padding: 16px;
  p { margin: 6px 0; font-size: 14px; }
}
</style>
