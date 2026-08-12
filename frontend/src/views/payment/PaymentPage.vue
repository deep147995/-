<template>
  <div class="payment-page">
    <h2>💳 支付结算中心</h2>
    <p class="subtitle">管理运输订单的支付与结算，支持全额/分期/信用多种方式</p>

    <!-- 统计卡片 -->
    <el-row :gutter="16" style="margin-bottom:20px;">
      <el-col :span="6" v-for="card in stats" :key="card.key">
        <el-card shadow="hover" :body-style="{ padding: '18px' }">
          <div class="stat-card">
            <span class="stat-icon">{{ card.icon }}</span>
            <div>
              <div class="stat-num" :style="{ color: card.color }">{{ card.count }}</div>
              <div class="stat-label">{{ card.label }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 筛选 & 支付列表 -->
    <el-radio-group v-model="statusFilter" @change="fetchList" style="margin-bottom:16px;">
      <el-radio-button value="">全部</el-radio-button>
      <el-radio-button value="pending">待支付</el-radio-button>
      <el-radio-button value="partial_paid">部分支付</el-radio-button>
      <el-radio-button value="paid">已付清</el-radio-button>
      <el-radio-button value="overdue">已逾期</el-radio-button>
    </el-radio-group>

    <el-table :data="payments" v-loading="loading" stripe>
      <el-table-column prop="payment_no" label="支付单号" width="190" />
      <el-table-column prop="shipment_no" label="运输单号" width="180" />
      <el-table-column label="金额" width="120">
        <template #default="{ row }">
          <strong style="color:var(--color-primary);">¥{{ (row.total_amount || 0).toLocaleString() }}</strong>
        </template>
      </el-table-column>
      <el-table-column label="支付方式" width="100">
        <template #default="{ row }">{{ row.payment_method_label }}</template>
      </el-table-column>
      <el-table-column label="结算类型" width="100">
        <template #default="{ row }">
          <el-tag :type="row.payment_type === 'full' ? '' : row.payment_type === 'installment' ? 'warning' : 'primary'"
                  size="small" effect="light">
            {{ row.payment_type_label }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="已付/总额" width="140">
        <template #default="{ row }">
          <span :style="{ color: row.status === 'paid' ? '#0F9D58' : 'var(--color-text)' }">
            ¥{{ (row.paid_amount || 0).toLocaleString() }}
          </span>
          <span style="color:var(--color-text-muted);"> / ¥{{ (row.total_amount || 0).toLocaleString() }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="statusTagType(row.status)" size="small">{{ row.status_label }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="分期进度" width="130" v-if="hasInstallment">
        <template #default="{ row }">
          <template v-if="row.payment_type === 'installment'">
            <el-progress
              :percentage="row.installment_count ? Math.round(row.paid_installments / row.installment_count * 100) : 0"
              :stroke-width="6"
              :status="row.status === 'paid' ? 'success' : undefined"
            />
            <span style="font-size:11px;color:var(--color-text-secondary);">
              {{ row.paid_installments }}/{{ row.installment_count }}期
            </span>
          </template>
          <template v-else>-</template>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="100" fixed="right">
        <template #default="{ row }">
          <el-button
            v-if="row.status === 'pending' || row.status === 'partial_paid'"
            size="small" type="primary"
            @click="openPayDialog(row)"
          >
            去支付
          </el-button>
          <el-button size="small" @click="openPayDialog(row)" v-else>详情</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-empty v-if="!loading && payments.length === 0" description="暂无支付记录">
      <template #description>
        <p>暂无支付记录</p>
        <p style="font-size:12px;color:var(--color-text-muted);">
          运输订单生成后可前往订单详情页发起支付
        </p>
      </template>
    </el-empty>

    <!-- 支付弹窗 -->
    <PaymentDialog
      v-model="dialogVisible"
      :amount="selectedPayment?.total_amount || 0"
      :shipment-id="selectedPayment?.shipment_id || 0"
      :payment="isNewPayment ? null : selectedPayment"
      @done="fetchList"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { paymentApi } from '@/api'
import PaymentDialog from '@/components/payment/PaymentDialog.vue'

const loading = ref(false)
const payments = ref<any[]>([])
const statusFilter = ref('')

const dialogVisible = ref(false)
const selectedPayment = ref<any>(null)
const isNewPayment = ref(false)

onMounted(() => { fetchList() })

async function fetchList() {
  loading.value = true
  try {
    const params: any = {}
    if (statusFilter.value) params.status = statusFilter.value
    payments.value = (await paymentApi.list(params) as any) || []
  } catch { payments.value = [] }
  finally { loading.value = false }
}

const hasInstallment = computed(() => payments.value.some(p => p.payment_type === 'installment'))

const stats = computed(() => {
  const all = payments.value
  return [
    { key: 'total', icon: '📋', count: all.length, label: '全部支付', color: '#1A73E8' },
    { key: 'pending', icon: '⏳', count: all.filter(p => p.status === 'pending' || p.status === 'partial_paid').length, label: '待付款', color: '#F4B400' },
    { key: 'paid', icon: '✅', count: all.filter(p => p.status === 'paid').length, label: '已付清', color: '#0F9D58' },
    { key: 'overdue', icon: '⚠️', count: all.filter(p => p.status === 'overdue').length, label: '已逾期', color: '#DB4437' },
  ]
})

function openPayDialog(payment: any) {
  selectedPayment.value = payment
  isNewPayment.value = false
  dialogVisible.value = true
}

function statusTagType(s: string) {
  const m: Record<string, string> = { pending: 'warning', partial_paid: 'primary', paid: 'success', overdue: 'danger', refunded: 'info' }
  return m[s] || 'info'
}
</script>

<style scoped lang="scss">
.payment-page { max-width: 1300px; margin: 0 auto; }
.subtitle { color: var(--color-text-secondary); margin: 4px 0 20px; }
.stat-card { display: flex; align-items: center; gap: 12px; }
.stat-icon { font-size: 28px; }
.stat-num { font-size: 22px; font-weight: 700; }
.stat-label { font-size: 12px; color: var(--color-text-secondary); }
</style>
