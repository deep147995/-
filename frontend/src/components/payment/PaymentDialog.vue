<template>
  <el-dialog
    v-model="visible"
    :title="isNew ? '💳 选择支付方式' : '💳 执行支付'"
    width="560px"
    :close-on-click-modal="false"
    destroy-on-close
  >
    <!-- 新建支付模式 -->
    <template v-if="isNew">
      <!-- 支付方式选择 -->
      <div class="section-title">选择支付方式</div>
      <el-row :gutter="12">
        <el-col :span="12" v-for="m in methods" :key="m.key" style="margin-bottom:12px;">
          <div class="method-card" :class="{ active: form.payment_method === m.key }"
               @click="form.payment_method = m.key">
            <span class="method-icon">{{ m.icon }}</span>
            <div>
              <div class="method-name">{{ m.label }}</div>
              <div class="method-desc">{{ m.desc }}</div>
            </div>
          </div>
        </el-col>
      </el-row>

      <!-- 支付类型 -->
      <div class="section-title" style="margin-top:20px;">选择结算方式</div>
      <el-radio-group v-model="form.payment_type" style="width:100%;margin-bottom:12px;">
        <el-radio-button value="full" style="width:33%;text-align:center;">💰 全额支付</el-radio-button>
        <el-radio-button value="installment" style="width:33%;text-align:center;"
                         :disabled="amount < 50000">📅 分期付款</el-radio-button>
        <el-radio-button value="credit" style="width:34%;text-align:center;">⏰ 信用结算</el-radio-button>
      </el-radio-group>

      <!-- 分期选项 -->
      <template v-if="form.payment_type === 'installment'">
        <el-alert type="info" :closable="false" style="margin-bottom:12px;">
          订单金额≥¥50,000时可使用分期付款，0手续费
        </el-alert>
        <div class="section-title">选择分期数</div>
        <el-radio-group v-model="form.installment_count" style="width:100%;">
          <el-radio-button v-for="opt in [3,6,12]" :key="opt" :value="opt"
                           style="width:33%;text-align:center;">
            {{ opt }}期
          </el-radio-button>
        </el-radio-group>
        <div class="calc-result">
          <span>每期金额：</span>
          <strong class="price">¥{{ (amount / form.installment_count).toFixed(2) }}</strong>
          <span class="text-muted"> × {{ form.installment_count }}期</span>
        </div>
      </template>

      <!-- 信用选项 -->
      <template v-if="form.payment_type === 'credit'">
        <div class="section-title">选择信用期</div>
        <el-radio-group v-model="form.credit_days" style="width:100%;">
          <el-radio-button v-for="opt in creditOptions" :key="opt.days" :value="opt.days"
                           style="width:33%;text-align:center;">
            {{ opt.label }}
          </el-radio-button>
        </el-radio-group>
        <div class="calc-result">
          <span>还款到期日：</span>
          <strong>{{ dueDateStr }}</strong>
          <span class="text-muted">（{{ form.credit_days }}天后）</span>
        </div>
      </template>

      <!-- 金额展示 -->
      <div class="amount-bar">
        <span>应付总额：</span>
        <span class="total-price">¥{{ amount.toLocaleString() }}</span>
      </div>
    </template>

    <!-- 已有支付：展示分期列表 -->
    <template v-else>
      <el-descriptions :column="2" border size="default" style="margin-bottom:16px;">
        <el-descriptions-item label="支付单号">{{ payment?.payment_no }}</el-descriptions-item>
        <el-descriptions-item label="支付方式">{{ payment?.payment_method_label }}</el-descriptions-item>
        <el-descriptions-item label="应付总额">¥{{ (payment?.total_amount || 0).toLocaleString() }}</el-descriptions-item>
        <el-descriptions-item label="已付金额">
          <span style="color:#0F9D58;font-weight:600;">¥{{ (payment?.paid_amount || 0).toLocaleString() }}</span>
        </el-descriptions-item>
      </el-descriptions>

      <!-- 分期或信用详情 -->
      <template v-if="payment?.payment_type === 'installment' && payment?.installments">
        <div class="section-title">分期还款明细</div>
        <div class="installment-list">
          <div v-for="inst in payment.installments" :key="inst.id" class="inst-row"
               :class="{ paid: inst.status === 'paid', overdue: inst.status === 'overdue', current: inst.status === 'pending' && payment.paid_installments + 1 === inst.installment_no }">
            <span class="inst-no">第{{ inst.installment_no }}期</span>
            <span class="inst-amount">¥{{ inst.amount.toLocaleString() }}</span>
            <span class="inst-due">{{ inst.due_date ? formatShort(inst.due_date) : '-' }} 到期</span>
            <el-tag v-if="inst.status === 'paid'" type="success" size="small">已付</el-tag>
            <el-tag v-else-if="inst.status === 'overdue'" type="danger" size="small">逾期</el-tag>
            <el-tag v-else type="info" size="small">待付</el-tag>
          </div>
        </div>
      </template>

      <template v-if="payment?.payment_type === 'credit'">
        <el-alert :type="payment.status === 'overdue' ? 'error' : 'warning'" :closable="false">
          信用结算到期日：<strong>{{ formatShort(payment.due_date) }}</strong>
          （{{ payment.credit_days }}天信用期）
        </el-alert>
      </template>
    </template>

    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button v-if="isNew" type="primary" :loading="acting" @click="doCreate">
        创建支付
      </el-button>
      <el-button v-else type="primary" :loading="acting" @click="doPay">
        确认支付 ¥{{ payAmount.toLocaleString() }}
      </el-button>
    </template>
  </el-dialog>

  <!-- 支付成功动画 -->
  <el-dialog v-model="showSuccess" title="" width="360px" :show-close="false" center>
    <div style="text-align:center;padding:20px;">
      <div style="font-size:56px;margin-bottom:12px;">✅</div>
      <div style="font-size:18px;font-weight:700;color:#0F9D58;">支付成功！</div>
      <div style="font-size:13px;color:var(--color-text-secondary);margin-top:8px;">
        交易流水号：{{ txnId }}
      </div>
      <el-button type="primary" style="margin-top:16px;" @click="showSuccess = false; visible = false; $emit('done')">
        完成
      </el-button>
    </div>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { paymentApi } from '@/api'

const props = defineProps<{
  modelValue: boolean
  amount: number
  shipmentId: number
  payment?: any        // 已有支付记录（非新建模式）
}>()

const emit = defineEmits(['update:modelValue', 'done'])

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const isNew = computed(() => !props.payment)

const acting = ref(false)
const showSuccess = ref(false)
const txnId = ref('')
const methods = ref<any[]>([])

const form = reactive({
  payment_method: 'wechat',
  payment_type: 'full',
  installment_count: 6,
  credit_days: 60,
})

const creditOptions = [
  { days: 30, label: '30天' },
  { days: 60, label: '60天' },
  { days: 90, label: '90天' },
]

const dueDateStr = computed(() => {
  const d = new Date()
  d.setDate(d.getDate() + form.credit_days)
  return d.toLocaleDateString('zh-CN')
})

const payAmount = computed(() => {
  if (!props.payment) return 0
  if (props.payment.payment_type === 'installment') {
    // 找到下一期待付
    const next = props.payment.installments?.find((i: any) => i.status === 'pending')
    return next?.amount || props.payment.installment_amount || 0
  }
  return props.payment.remaining_amount || props.payment.total_amount || 0
})

watch(() => props.modelValue, async (v) => {
  if (v && isNew.value) {
    try {
      const res: any = await paymentApi.methods()
      methods.value = res.methods || []
    } catch { methods.value = [] }
  }
})

async function doCreate() {
  acting.value = true
  try {
    await paymentApi.create({
      shipment_id: props.shipmentId,
      payment_method: form.payment_method,
      payment_type: form.payment_type,
      installment_count: form.payment_type === 'installment' ? form.installment_count : 0,
      credit_days: form.payment_type === 'credit' ? form.credit_days : 0,
    })
    ElMessage.success('支付记录已创建')
    emit('done')
    visible.value = false
  } catch { /* ignore */ }
  finally { acting.value = false }
}

async function doPay() {
  if (!props.payment) return
  acting.value = true
  try {
    const body: any = {}
    if (props.payment.payment_type === 'installment') {
      const next = props.payment.installments?.find((i: any) => i.status === 'pending')
      body.installment_no = next?.installment_no
    }
    const res: any = await paymentApi.pay(props.payment.id, body)
    txnId.value = res.transaction_id || ''
    showSuccess.value = true
  } catch { /* ignore */ }
  finally { acting.value = false }
}

function formatShort(d: string) {
  if (!d) return ''
  return new Date(d).toLocaleDateString('zh-CN')
}
</script>

<style scoped lang="scss">
.section-title { font-weight: 600; font-size: 14px; margin-bottom: 10px; color: var(--color-text); }
.method-card {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 12px; border: 2px solid var(--color-border-light);
  border-radius: 10px; cursor: pointer; transition: all 0.2s;
  &:hover { border-color: var(--color-primary-light); }
  &.active { border-color: var(--color-primary); background: rgba(26,115,232,0.04); }
  .method-icon { font-size: 24px; }
  .method-name { font-size: 13px; font-weight: 600; }
  .method-desc { font-size: 11px; color: var(--color-text-muted); margin-top: 2px; }
}
.calc-result {
  margin-top: 12px; padding: 10px 14px; background: #F5F7FA;
  border-radius: 8px; font-size: 14px;
  .price { color: var(--color-primary); font-size: 18px; }
  .text-muted { color: var(--color-text-secondary); font-size: 12px; }
}
.amount-bar {
  margin-top: 16px; padding: 14px 18px;
  background: linear-gradient(135deg, #1A73E8, #4285F4);
  border-radius: 10px; color: #fff; display: flex;
  justify-content: space-between; align-items: center;
  font-size: 14px;
  .total-price { font-size: 22px; font-weight: 700; }
}
.installment-list {
  .inst-row {
    display: flex; align-items: center; gap: 12px;
    padding: 10px 12px; margin-bottom: 6px;
    border: 1px solid var(--color-border-light); border-radius: 8px;
    font-size: 13px;
    &.paid { background: #F0FFF4; border-color: #C6F6D5; }
    &.overdue { background: #FFF5F5; border-color: #FED7D7; }
    &.current { border-color: var(--color-primary); background: rgba(26,115,232,0.04); }
    .inst-no { font-weight: 600; width: 55px; }
    .inst-amount { flex: 1; }
    .inst-due { color: var(--color-text-secondary); font-size: 12px; }
  }
}
</style>
