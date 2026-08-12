<template>
  <div class="shipment-detail-page" v-loading="loading">
    <el-page-header @back="$router.back()" content="运输订单详情" />

    <div v-if="shipment" style="margin-top:20px;">
      <el-row :gutter="20">
        <!-- 左侧：信息 + 追踪 -->
        <el-col :span="16">
          <!-- 状态横幅 -->
          <div class="status-banner" :class="'banner-' + shipment.status">
            <div class="banner-icon">
              <span v-if="shipment.status === 'pending'">📋</span>
              <span v-else-if="shipment.status === 'in_transit'">🚚</span>
              <span v-else>✅</span>
            </div>
            <div class="banner-text">
              <div class="banner-title">{{ statusBannerTitle }}</div>
              <div class="banner-sub">
                运输单号：{{ shipment.shipment_no }}
                <span v-if="shipment.carrier_name"> | 承运方：{{ shipment.carrier_name }}</span>
              </div>
            </div>
            <div class="banner-actions" v-if="canAct || canPay">
              <!-- 去支付按钮（托运人） -->
              <el-button
                v-if="canPay"
                type="primary" size="large" @click="goPay"
              >
                💳 去支付
              </el-button>
              <el-button
                v-if="shipment.status === 'pending'"
                type="primary" size="large" @click="quickAction('loaded')"
              >
                🚚 开始运输
              </el-button>
              <el-button
                v-if="shipment.status === 'in_transit'"
                type="success" size="large" @click="quickAction('unloaded')"
              >
                ✅ 确认送达
              </el-button>
              <el-button
                v-if="shipment.status === 'in_transit'"
                type="warning" size="large" @click="quickAction('arrived')"
              >
                📍 到达中转站
              </el-button>
            </div>
          </div>

          <!-- 基本信息 -->
          <div class="card-panel">
            <div class="card-title">基本信息</div>
            <el-descriptions :column="2" border size="large">
              <el-descriptions-item label="运输单号">{{ shipment.shipment_no }}</el-descriptions-item>
              <el-descriptions-item label="状态">
                <el-tag :type="statusType(shipment.status)" size="large" effect="light">
                  {{ statusLabel(shipment.status) }}
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="托运人">{{ shipment.shipper_name || '-' }}</el-descriptions-item>
              <el-descriptions-item label="承运人">{{ shipment.carrier_name || '-' }}</el-descriptions-item>
              <el-descriptions-item label="总费用">
                <strong style="color:var(--color-primary);">¥{{ (shipment.total_cost || 0).toLocaleString() }}</strong>
              </el-descriptions-item>
              <el-descriptions-item label="创建时间">{{ formatDate(shipment.created_at) }}</el-descriptions-item>
            </el-descriptions>
          </div>

          <!-- 货物信息 -->
          <div class="card-panel" v-if="hasCargoInfo">
            <div class="card-title">货物信息</div>
            <el-descriptions :column="2" border size="default">
              <el-descriptions-item label="货物名称">{{ cargoName }}</el-descriptions-item>
              <el-descriptions-item label="重量">{{ cargoWeight }} 吨</el-descriptions-item>
            </el-descriptions>
          </div>

          <!-- 🗺️ 地图视图 -->
          <div class="card-panel">
            <div class="card-title">🗺️ 运输位置地图</div>
            <ShipmentMap
              :route-nodes="mapNodes"
              :path-names="pathNames"
              :events="shipment.events"
              :current-status="shipment.status"
            />
          </div>

          <!-- 运输轨迹时间线 -->
          <div class="card-panel">
            <div class="card-title">运输轨迹</div>
            <el-timeline v-if="shipment.events?.length">
              <el-timeline-item
                v-for="evt in shipment.events"
                :key="evt.id"
                :timestamp="formatDate(evt.timestamp)"
                placement="top"
                :color="eventColor(evt.event_type)"
                :icon="eventIcon(evt.event_type)"
              >
                <div style="display:flex;align-items:center;gap:8px;">
                  <strong>{{ evt.node_name || evt.location }}</strong>
                  <el-tag :type="eventTagType(evt.event_type)" size="small" effect="light">
                    {{ evt.label }}
                  </el-tag>
                </div>
                <div v-if="evt.note" class="event-note">{{ evt.note }}</div>
              </el-timeline-item>
            </el-timeline>
            <el-empty v-else description="暂无追踪记录" :image-size="50" />
          </div>
        </el-col>

        <!-- 右侧：状态操作面板 -->
        <el-col :span="8">
          <div class="sticky-panel">
            <!-- 进度指示器 -->
            <div class="card-panel">
              <div class="card-title">运输进度</div>
              <el-steps :active="progressActive" direction="vertical" finish-status="success">
                <el-step title="待发运" description="等待承运人开始运输" />
                <el-step title="运输中" description="货物在途运输" />
                <el-step title="已送达" description="货物已到达目的地" />
              </el-steps>
            </div>

            <!-- 状态更新表单 -->
            <div class="card-panel update-panel" v-if="shipment.status !== 'delivered' && shipment.status !== 'completed'">
              <div class="card-title">📝 推送状态更新</div>

              <!-- 快捷操作按钮 -->
              <div class="quick-actions">
                <el-button
                  v-if="shipment.status === 'pending'"
                  type="primary" style="width:100%;margin-bottom:8px;"
                  @click="quickAction('loaded')"
                >
                  🚚 确认装车，开始运输
                </el-button>

                <template v-if="shipment.status === 'in_transit'">
                  <el-button
                    type="primary" style="width:100%;margin-bottom:8px;"
                    @click="quickAction('departed')"
                  >
                    📤 从当前节点发车
                  </el-button>
                  <el-button
                    type="warning" style="width:100%;margin-bottom:8px;"
                    @click="quickAction('arrived')"
                  >
                    📥 到达下一节点
                  </el-button>
                  <el-button
                    type="info" style="width:100%;margin-bottom:8px;"
                    @click="quickAction('transshipping')"
                  >
                    🔄 正在进行换装中转
                  </el-button>
                  <el-button
                    type="success" style="width:100%;margin-bottom:8px;"
                    @click="quickAction('unloaded')"
                  >
                    ✅ 已卸货，确认送达
                  </el-button>
                </template>

                <el-button
                  style="width:100%;margin-bottom:8px;"
                  @click="quickAction('exception')"
                >
                  ⚠️ 上报异常/延误
                </el-button>
              </div>

              <el-divider />

              <!-- 自定义表单 -->
              <el-form :model="eventForm" label-width="80px" size="default">
                <el-form-item label="事件类型">
                  <el-select v-model="eventForm.event_type" style="width:100%;">
                    <el-option label="🚚 已装车/船" value="loaded" />
                    <el-option label="📤 已发出" value="departed" />
                    <el-option label="📥 已到达" value="arrived" />
                    <el-option label="🔄 换装中" value="transshipping" />
                    <el-option label="✅ 已卸货" value="unloaded" />
                    <el-option label="⚠️ 异常/延误" value="exception" />
                  </el-select>
                </el-form-item>
                <el-form-item label="节点/位置">
                  <el-input v-model="eventForm.location" placeholder="如：长沙霞凝港" />
                </el-form-item>
                <el-form-item label="备注">
                  <el-input
                    v-model="eventForm.note"
                    type="textarea"
                    :rows="2"
                    placeholder="补充说明（选填）"
                  />
                </el-form-item>
                <el-form-item>
                  <el-button type="primary" :loading="pushing" @click="pushEvent" style="width:100%;">
                    提交更新
                  </el-button>
                </el-form-item>
              </el-form>
            </div>

            <!-- 已完成提示 -->
            <div class="card-panel" v-else>
              <el-result icon="success" title="运输已完成" sub-title="该订单已完成所有运输环节" />
            </div>
          </div>
        </el-col>
      </el-row>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { shipmentApi, nodeApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import ShipmentMap from '@/components/map/ShipmentMap.vue'
import type { ShipmentItem } from '@/types'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const loading = ref(false)
const pushing = ref(false)
const shipment = ref<ShipmentItem | null>(null)

// 地图数据
const mapNodes = ref<Array<{ id: number; name: string; lat: number; lng: number }>>([])
const pathNames = ref<string[]>([])

const eventForm = reactive({
  event_type: 'departed',
  location: '',
  note: '',
})

// 承运人才能操作
const canAct = computed(() => {
  return auth.user?.role === 'carrier' || auth.user?.role === 'admin'
})

// 托运人可对 pending 状态订单发起支付
const canPay = computed(() => {
  return (auth.user?.role === 'shipper' || auth.user?.role === 'admin') &&
    shipment.value?.status === 'pending'
})

function goPay() {
  if (!shipment.value) return
  router.push(`/payments`)
}

const hasCargoInfo = computed(() => {
  const info = shipment.value?.cargo_info
  return info && (typeof info === 'object') && (info.cargo_name || info.weight_ton)
})

const cargoName = computed(() => {
  const info = shipment.value?.cargo_info
  if (typeof info === 'object' && info?.cargo_name) return info.cargo_name
  return '-'
})

const cargoWeight = computed(() => {
  const info = shipment.value?.cargo_info
  if (typeof info === 'object' && info?.weight_ton) return info.weight_ton
  return '-'
})

const progressActive = computed(() => {
  const s = shipment.value?.status
  if (s === 'pending') return 0
  if (s === 'in_transit') return 1
  if (s === 'delivered' || s === 'completed') return 3
  return 0
})

const statusBannerTitle = computed(() => {
  const m: Record<string, string> = {
    pending: '订单待发运',
    pending_review: '订单审核中',
    review_rejected: '订单审核驳回',
    in_transit: '货物运输中',
    delivered: '已送达',
    completed: '运输完成',
  }
  return m[shipment.value?.status || ''] || '未知状态'
})

onMounted(() => { fetchDetail() })

// 当 shipment 变化时加载地图节点坐标
watch(() => shipment.value, async (val) => {
  if (!val) return
  const info = val.route_info
  if (typeof info === 'object') {
    const names = info.path_names || []
    pathNames.value = names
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

async function fetchDetail() {
  const id = Number(route.params.id)
  if (!id) return
  loading.value = true
  try {
    const res = await shipmentApi.detail(id)
    shipment.value = res as any
  } catch { /* ignore */ }
  finally { loading.value = false }
}

function quickAction(eventType: string) {
  eventForm.event_type = eventType
  // 预填位置（如果有 route_info 中的最后一个节点）
  const info = shipment.value?.route_info
  if (typeof info === 'object') {
    const names = info.path_names || []
    if (eventType === 'loaded' && names.length > 0) {
      eventForm.location = names[0]
    } else if ((eventType === 'arrived' || eventType === 'unloaded') && names.length > 0) {
      eventForm.location = names[names.length - 1]
    }
  }
  if (!eventForm.location) eventForm.location = ''
  eventForm.note = ''
}

async function pushEvent() {
  const id = Number(route.params.id)
  if (!id) return
  if (!eventForm.location.trim()) {
    ElMessage.warning('请输入节点/位置信息')
    return
  }
  pushing.value = true
  try {
    await shipmentApi.pushEvent(id, {
      event_type: eventForm.event_type,
      location: eventForm.location,
      note: eventForm.note,
      node_name: eventForm.location,
    })
    ElMessage.success('状态更新成功！')
    eventForm.location = ''
    eventForm.note = ''
    await fetchDetail()
  } catch { /* ignore */ }
  finally { pushing.value = false }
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

function eventColor(t: string) {
  const m: Record<string, string> = {
    loaded: '#1A73E8', departed: '#1A73E8', arrived: '#0F9D58',
    transshipping: '#F4B400', unloaded: '#0F9D58', exception: '#DB4437',
  }
  return m[t] || '#1A73E8'
}

function eventIcon(t: string) {
  const m: Record<string, string> = {
    loaded: 'Van', departed: 'Promotion', arrived: 'MapLocation',
    transshipping: 'Connection', unloaded: 'CircleCheck', exception: 'Warning',
  }
  return m[t] || 'InfoFilled'
}

function eventTagType(t: string) {
  const m: Record<string, string> = {
    loaded: 'primary', departed: 'primary', arrived: 'success',
    transshipping: 'warning', unloaded: 'success', exception: 'danger',
  }
  return m[t] || 'info'
}

function formatDate(d: string) {
  if (!d) return ''
  return new Date(d).toLocaleString('zh-CN')
}
</script>

<style scoped lang="scss">
.shipment-detail-page {
  max-width: 1300px;
  margin: 0 auto;
}

// 状态横幅
.status-banner {
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 24px 28px;
  border-radius: 14px;
  margin-bottom: 20px;
  color: #fff;

  &.banner-pending {
    background: linear-gradient(135deg, #5F6368, #80868B);
  }
  &.banner-pending_review {
    background: linear-gradient(135deg, #F4B400, #F9A825);
  }
  &.banner-review_rejected {
    background: linear-gradient(135deg, #DB4437, #EA4335);
  }
  &.banner-in_transit {
    background: linear-gradient(135deg, #1A73E8, #4285F4);
  }
  &.banner-delivered, &.banner-completed {
    background: linear-gradient(135deg, #0F9D58, #34A853);
  }

  .banner-icon {
    font-size: 40px;
    line-height: 1;
  }
  .banner-text {
    flex: 1;
    .banner-title { font-size: 20px; font-weight: 700; }
    .banner-sub { font-size: 13px; opacity: 0.9; margin-top: 4px; }
  }
  .banner-actions {
    display: flex;
    gap: 8px;
  }
}

.event-note {
  color: var(--color-text-secondary);
  font-size: 12px;
  margin-top: 4px;
}

.sticky-panel {
  position: sticky;
  top: 24px;
}

.update-panel {
  border: 2px solid var(--color-primary-light);

  .quick-actions {
    margin-bottom: 4px;
  }
}

:deep(.el-descriptions__body .el-descriptions__table.is-bordered) {
  border-collapse: collapse;
}
</style>
