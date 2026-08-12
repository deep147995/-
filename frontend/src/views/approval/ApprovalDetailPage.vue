<template>
  <div class="approval-detail-page" v-loading="loading">
    <el-page-header @back="$router.back()" content="审核详情" />

    <div v-if="approval" style="margin-top:20px;">
      <!-- 审核状态横幅 -->
      <div class="status-banner" :class="'banner-' + approval.status">
        <span style="font-size:32px;">{{ statusIcon }}</span>
        <div>
          <div style="font-size:18px;font-weight:700;">{{ statusTitle }}</div>
          <div style="font-size:13px;opacity:0.9;">
            订单号：{{ approval.target_no }} | 金额：¥{{ (approval.total_cost || 0).toLocaleString() }}
          </div>
        </div>
      </div>

      <el-row :gutter="20">
        <!-- 左侧 -->
        <el-col :span="16">
          <!-- 订单信息 -->
          <el-card shadow="never" style="margin-bottom:16px;">
            <template #header><span class="card-title">📦 订单基本信息</span></template>
            <el-descriptions v-if="approval.shipment" :column="2" border size="default">
              <el-descriptions-item label="运输单号">{{ approval.shipment.shipment_no }}</el-descriptions-item>
              <el-descriptions-item label="状态">
                <el-tag :type="shipStatusType(approval.shipment.status)" size="small">
                  {{ shipStatusLabel(approval.shipment.status) }}
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="托运方">{{ approval.shipment.shipper_name || '-' }}</el-descriptions-item>
              <el-descriptions-item label="承运方">{{ approval.shipment.carrier_name || '-' }}</el-descriptions-item>
              <el-descriptions-item label="总费用">
                <strong style="color:var(--color-primary);">¥{{ (approval.shipment.total_cost || 0).toLocaleString() }}</strong>
              </el-descriptions-item>
              <el-descriptions-item label="提交人">{{ approval.submitter_name || '-' }}</el-descriptions-item>
            </el-descriptions>
          </el-card>

          <!-- 审核流程 -->
          <el-card shadow="never">
            <template #header><span class="card-title">🔄 审核流程</span></template>
            <el-steps :active="currentStepActive" finish-status="success" align-center style="margin-bottom:24px;">
              <el-step title="提交审核" :description="formatDate(approval.created_at)" />
              <el-step
                v-for="step in approval.steps"
                :key="step.level"
                :title="step.level_label"
                :status="stepStatus(step)"
                :description="stepDescription(step)"
              />
              <el-step title="审核完成" :status="approval.status === 'approved' ? 'success' : approval.status === 'rejected' ? 'error' : 'wait'" />
            </el-steps>

            <!-- 审核操作区 -->
            <div v-if="canReview" class="review-area">
              <el-alert type="info" :closable="false" style="margin-bottom:16px;">
                当前待处理：<strong>{{ currentPendingStep?.level_label }}</strong>
                <template v-if="currentPendingStep?.action">— {{ currentPendingStep.action === 'approved' ? '已通过' : '已驳回' }}</template>
              </el-alert>

              <el-form :model="reviewForm" label-width="80px">
                <el-form-item label="审核意见">
                  <el-input v-model="reviewForm.comment" type="textarea" :rows="3"
                            :placeholder="'请填写' + (currentPendingStep?.level_label || '') + '意见...'" />
                </el-form-item>
                <el-form-item>
                  <el-button type="success" size="large" :loading="acting" @click="doReview('approved')">
                    ✅ 审核通过
                  </el-button>
                  <el-button type="danger" size="large" :loading="acting" @click="doReview('rejected')">
                    ❌ 驳回
                  </el-button>
                </el-form-item>
              </el-form>
            </div>

            <!-- 审核历史 -->
            <div v-if="actedSteps.length" style="margin-top:16px;">
              <el-divider />
              <div class="card-title" style="margin-bottom:12px;">📝 审核历史</div>
              <el-timeline>
                <el-timeline-item
                  v-for="step in actedSteps"
                  :key="step.id"
                  :timestamp="formatDate(step.acted_at)"
                  placement="top"
                  :color="step.action === 'approved' ? '#0F9D58' : '#DB4437'"
                >
                  <div>
                    <el-tag :type="step.action === 'approved' ? 'success' : 'danger'" size="small">
                      {{ step.action === 'approved' ? '通过' : '驳回' }}
                    </el-tag>
                    <span style="margin-left:8px;font-weight:500;">{{ step.level_label }}</span>
                    <span style="margin-left:8px;color:var(--color-text-secondary);">
                      — {{ step.approver_name || '管理员' }}
                    </span>
                  </div>
                  <div v-if="step.comment" style="margin-top:4px;color:var(--color-text-secondary);">
                    {{ step.comment }}
                  </div>
                </el-timeline-item>
              </el-timeline>
            </div>
          </el-card>
        </el-col>

        <!-- 右侧：信息面板 -->
        <el-col :span="8">
          <el-card shadow="never" class="info-card">
            <template #header><span>📋 审核信息</span></template>
            <el-descriptions :column="1" size="default">
              <el-descriptions-item label="审核编号">#{{ approval.id }}</el-descriptions-item>
              <el-descriptions-item label="审核类型">运输订单</el-descriptions-item>
              <el-descriptions-item label="订单金额">
                <strong style="color:#DB4437;">¥{{ (approval.total_cost || 0).toLocaleString() }}</strong>
              </el-descriptions-item>
              <el-descriptions-item label="审核级别">{{ approval.total_levels }} 级审核</el-descriptions-item>
              <el-descriptions-item label="当前状态">
                <el-tag :type="statusTagType(approval.status)">{{ statusLabel(approval.status) }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="提交时间">{{ formatDate(approval.created_at) }}</el-descriptions-item>
              <el-descriptions-item label="更新时间">{{ formatDate(approval.updated_at) }}</el-descriptions-item>
            </el-descriptions>
          </el-card>

          <!-- 审核说明 -->
          <el-card shadow="never" style="margin-top:16px;">
            <template #header><span>ℹ️ 审核说明</span></template>
            <ul style="padding-left:16px;font-size:13px;color:var(--color-text-secondary);line-height:2;">
              <li>大额订单（≥¥50,000）自动触发审核</li>
              <li>一级审核：复核订单信息和价格合理性</li>
              <li>二级审核：终审确认，通过后订单正式生效</li>
              <li>驳回的订单托运人可修改后重新提交</li>
            </ul>
          </el-card>
        </el-col>
      </el-row>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { approvalApi } from '@/api'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const auth = useAuthStore()
const loading = ref(false)
const acting = ref(false)
const approval = ref<any>(null)

const reviewForm = reactive({ comment: '' })

const isAdmin = computed(() => auth.user?.role === 'admin')

onMounted(() => { fetchDetail() })

async function fetchDetail() {
  const id = Number(route.params.id)
  if (!id) return
  loading.value = true
  try {
    approval.value = await approvalApi.detail(id) as any
  } catch { /* ignore */ }
  finally { loading.value = false }
}

const canReview = computed(() => {
  if (!isAdmin.value || !approval.value) return false
  return approval.value.status === 'pending' || approval.value.status === 'level1_ok'
})

const currentPendingStep = computed(() => {
  if (!approval.value?.steps) return null
  return approval.value.steps.find((s: any) => !s.action)
})

const actedSteps = computed(() => {
  if (!approval.value?.steps) return []
  return approval.value.steps.filter((s: any) => s.action)
})

const currentStepActive = computed(() => {
  if (!approval.value) return 0
  if (approval.value.status === 'approved') return approval.value.total_levels + 1
  if (approval.value.status === 'rejected') {
    const acted = approval.value.steps?.filter((s: any) => s.action === 'rejected').length || 0
    return acted || 1
  }
  return (approval.value.current_level || 0)
})

const statusIcon = computed(() => {
  const m: Record<string, string> = { pending: '⏳', level1_ok: '🔄', approved: '✅', rejected: '❌' }
  return m[approval.value?.status] || '⏳'
})

const statusTitle = computed(() => {
  const m: Record<string, string> = {
    pending: '待一级审核', level1_ok: '一级已通过，待终审',
    approved: '审核已通过', rejected: '审核已驳回',
  }
  return m[approval.value?.status] || '审核中'
})

function stepStatus(step: any) {
  if (step.action === 'approved') return 'success'
  if (step.action === 'rejected') return 'error'
  if (approval.value?.status === 'approved') return 'success' // 后续步骤在全部通过后也显示成功
  return 'wait'
}

function stepDescription(step: any) {
  if (step.action === 'approved') return `通过 — ${step.approver_name || '管理员'}`
  if (step.action === 'rejected') return `驳回 — ${step.approver_name || '管理员'}`
  return ''
}

async function doReview(action: string) {
  const id = Number(route.params.id)
  if (!id) return
  acting.value = true
  try {
    await approvalApi.review(id, { action, comment: reviewForm.comment })
    const label = action === 'approved' ? '通过' : '驳回'
    ElMessage.success(`审核已${label}`)
    reviewForm.comment = ''
    await fetchDetail()
  } catch { /* ignore */ }
  finally { acting.value = false }
}

function statusTagType(s: string) {
  const m: Record<string, string> = { pending: 'warning', level1_ok: 'primary', approved: 'success', rejected: 'danger' }
  return m[s] || 'info'
}

function statusLabel(s: string) {
  const m: Record<string, string> = { pending: '待审核', level1_ok: '一级通过', approved: '已通过', rejected: '已驳回' }
  return m[s] || s
}

function shipStatusType(s: string) {
  const m: Record<string, string> = {
    pending: 'info', pending_review: 'warning', review_rejected: 'danger',
    in_transit: '', delivered: 'success', completed: 'success',
  }
  return m[s] || 'info'
}

function shipStatusLabel(s: string) {
  const m: Record<string, string> = {
    pending: '待发运', pending_review: '审核中', review_rejected: '审核驳回',
    in_transit: '运输中', delivered: '已送达', completed: '已完成',
    cancelled: '已取消',
  }
  return m[s] || s
}

function formatDate(d: string) { return d ? new Date(d).toLocaleString('zh-CN') : '' }
</script>

<style scoped lang="scss">
.approval-detail-page { max-width: 1200px; margin: 0 auto; }

.status-banner {
  display: flex; align-items: center; gap: 16px;
  padding: 20px 24px; border-radius: 12px; margin-bottom: 20px; color: #fff;
  &.banner-pending { background: linear-gradient(135deg, #F4B400, #F9A825); }
  &.banner-level1_ok { background: linear-gradient(135deg, #1A73E8, #4285F4); }
  &.banner-approved { background: linear-gradient(135deg, #0F9D58, #34A853); }
  &.banner-rejected { background: linear-gradient(135deg, #DB4437, #EA4335); }
}

.card-title { font-weight: 600; font-size: 14px; }
.review-area { border: 2px dashed var(--color-primary-light); border-radius: 10px; padding: 20px; }
.info-card { ul { margin: 0; } }
</style>
