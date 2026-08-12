<template>
  <div class="quote-hall-page">
    <h2>询价大厅</h2>
    <p style="color:var(--color-text-secondary);margin-bottom:16px;">查看待报价的询价单</p>

    <el-table :data="inquiries" v-loading="loading" stripe @row-click="showQuoteDialog">
      <el-table-column prop="inquiry_no" label="询价单号" width="200" />
      <el-table-column prop="cargo_name" label="货物" width="120" />
      <el-table-column prop="weight_ton" label="重量(吨)" width="100" />
      <el-table-column label="起→终" width="180">
        <template #default="{ row }">{{ row.origin_city }} → {{ row.dest_city }}</template>
      </el-table-column>
      <el-table-column prop="desired_price" label="期望价(元/吨)" width="120" />
      <el-table-column prop="desired_time_h" label="期望时效(h)" width="110" />
      <el-table-column prop="quotation_count" label="报价数" width="80" />
      <el-table-column prop="status" label="状态" width="80">
        <template #default="{ row }">
          <el-tag :type="row.status === 'bidding' ? 'primary' : 'warning'" size="small">
            {{ row.status === 'open' ? '待报价' : '报价中' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="100">
        <template #default="">
          <el-button size="small" type="primary">报价</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-empty v-if="!loading && inquiries.length === 0" description="暂无待报价的询价单" />

    <!-- 报价弹窗 -->
    <el-dialog v-model="dialogVisible" title="提交报价" width="420px">
      <el-form :model="quoteForm" label-width="110px" v-if="selectedInquiry">
        <el-form-item label="询价单">
          <span>{{ selectedInquiry.inquiry_no }}</span>
        </el-form-item>
        <el-form-item label="货物">
          <span>{{ selectedInquiry.cargo_name }} / {{ selectedInquiry.weight_ton }}吨</span>
        </el-form-item>
        <el-form-item label="报价(元/吨)" required>
          <el-input-number v-model="quoteForm.price_per_ton" :min="1" style="width:100%;" />
        </el-form-item>
        <el-form-item label="可执行天数">
          <el-input-number v-model="quoteForm.available_days" :min="1" :max="90" style="width:100%;" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="quoteForm.note" placeholder="备注信息（选填）" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitQuote">提交报价</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { inquiryApi } from '@/api'
import type { InquiryItem } from '@/types'

const loading = ref(false)
const inquiries = ref<InquiryItem[]>([])
const dialogVisible = ref(false)
const submitting = ref(false)
const selectedInquiry = ref<InquiryItem | null>(null)

const quoteForm = reactive({
  price_per_ton: 180,
  available_days: 5,
  note: '',
})

onMounted(() => { fetchHall() })

async function fetchHall() {
  loading.value = true
  try {
    const res = await inquiryApi.list() as any
    inquiries.value = res || []
  } catch { /* ignore */ }
  finally { loading.value = false }
}

function showQuoteDialog(row: InquiryItem) {
  selectedInquiry.value = row
  quoteForm.price_per_ton = row.desired_price ? Math.round(row.desired_price * 0.95) : 180
  dialogVisible.value = true
}

async function submitQuote() {
  if (!selectedInquiry.value) return
  submitting.value = true
  try {
    await inquiryApi.quote(selectedInquiry.value.id, {
      price_per_ton: quoteForm.price_per_ton,
      available_days: quoteForm.available_days,
      note: quoteForm.note,
    })
    ElMessage.success('报价提交成功')
    dialogVisible.value = false
    fetchHall()
  } catch { /* ignore */ }
  finally { submitting.value = false }
}
</script>

<style scoped lang="scss">
.quote-hall-page { max-width: 1200px; margin: 0 auto; }
h2 { font-size: 20px; font-weight: 600; }
</style>
