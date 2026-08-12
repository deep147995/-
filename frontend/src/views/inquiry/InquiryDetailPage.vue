<template>
  <div class="inquiry-detail-page" v-loading="loading">
    <el-page-header @back="$router.back()" content="询价详情" />

    <div v-if="inquiry" style="margin-top:16px;">
      <!-- 询价基本信息 -->
      <div class="card-panel">
        <el-descriptions :column="2" border size="large">
          <el-descriptions-item label="询价单号">{{ inquiry.inquiry_no }}</el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="inquiry.status === 'accepted' ? 'success' : 'warning'">
              {{ inquiry.status === 'open' ? '待报价' : inquiry.status === 'bidding' ? '报价中' : inquiry.status === 'accepted' ? '已接受' : '已关闭' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="货物">{{ inquiry.cargo_name }}</el-descriptions-item>
          <el-descriptions-item label="品类">{{ inquiry.cargo_type }}</el-descriptions-item>
          <el-descriptions-item label="重量">{{ inquiry.weight_ton }} 吨</el-descriptions-item>
          <el-descriptions-item label="起→终">{{ inquiry.origin_city }} → {{ inquiry.dest_city }}</el-descriptions-item>
          <el-descriptions-item label="期望价格">{{ inquiry.desired_price ? `¥${inquiry.desired_price}/吨` : '不限' }}</el-descriptions-item>
          <el-descriptions-item label="期望时效">{{ inquiry.desired_time_h ? `${inquiry.desired_time_h}h` : '不限' }}</el-descriptions-item>
        </el-descriptions>
      </div>

      <!-- 已接受提示 -->
      <div class="card-panel accepted-notice" v-if="inquiry.status === 'accepted'">
        <div style="display:flex;align-items:center;justify-content:space-between;">
          <div>
            <el-icon :size="20" color="#0F9D58"><CircleCheckFilled /></el-icon>
            <span style="font-weight:600;margin-left:8px;">已接受报价，运输订单已生成</span>
          </div>
          <el-button type="warning" @click="cancelAccept">
            取消接受，重新选择
          </el-button>
        </div>
      </div>

      <!-- 报价列表 -->
      <div class="card-panel">
        <h3 class="card-title">承运人报价（{{ quotes.length }}）</h3>
        <el-table :data="quotes" stripe v-if="quotes.length">
          <el-table-column prop="carrier_name" label="承运人" width="180" />
          <el-table-column prop="price_per_ton" label="单价(元/吨)" width="120" />
          <el-table-column prop="total_price" label="总价" width="120" />
          <el-table-column prop="available_days" label="可执行天数" width="100" />
          <el-table-column prop="note" label="备注" min-width="160" />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="row.status === 'accepted' ? 'success' : row.status === 'rejected' ? 'danger' : 'warning'" size="small">
                {{ row.status === 'pending' ? '待确认' : row.status === 'accepted' ? '已接受' : '已拒绝' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="100" v-if="inquiry.status === 'bidding'">
            <template #default="{ row }">
              <el-button size="small" type="success" :disabled="row.status !== 'pending'"
                         @click="acceptQuote(row.id)">
                接受
              </el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-empty v-else description="暂无报价" :image-size="60" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { inquiryApi } from '@/api'
import type { InquiryItem, QuotationItem } from '@/types'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const inquiry = ref<InquiryItem | null>(null)
const quotes = ref<QuotationItem[]>([])

onMounted(() => { loadDetail() })

async function acceptQuote(quoteId: number) {
  try {
    await ElMessageBox.confirm('确认接受此报价？将自动生成运输订单。', '确认接受', { type: 'success' })
  } catch { return }

  try {
    const id = Number(route.params.id)
    await inquiryApi.accept(id, quoteId)
    ElMessage.success('报价已接受，运输订单已生成')
    // 重新加载页面数据
    await loadDetail()
  } catch { /* ignore */ }
}

async function cancelAccept() {
  try {
    await ElMessageBox.confirm(
      '取消接受将回退询价单到"报价中"状态，已生成的运输订单将被取消。确定要继续吗？',
      '确认取消接受',
      { type: 'warning', confirmButtonText: '确定取消', cancelButtonText: '保留' }
    )
  } catch { return }

  try {
    const id = Number(route.params.id)
    await inquiryApi.cancelAccept(id)
    ElMessage.success('已取消接受，询价单恢复为报价中状态')
    await loadDetail()
  } catch { /* ignore */ }
}

async function loadDetail() {
  const id = Number(route.params.id)
  if (!id) return
  loading.value = true
  try {
    const res = await inquiryApi.detail(id) as any
    inquiry.value = res
    quotes.value = res.quotations || []
  } catch { /* ignore */ }
  finally { loading.value = false }
}
</script>

<style scoped lang="scss">
.inquiry-detail-page { max-width: 1000px; margin: 0 auto; }
</style>
