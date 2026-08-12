<template>
  <div class="inquiry-list-page">
    <div class="page-header">
      <h2>我的询价</h2>
      <el-button type="primary" @click="$router.push('/inquiries/create')">发布询价</el-button>
    </div>

    <el-tabs v-model="activeTab" @tab-change="fetchList">
      <el-tab-pane label="全部" name="" />
      <el-tab-pane label="报价中" name="open" />
      <el-tab-pane label="已接受" name="accepted" />
      <el-tab-pane label="已关闭" name="closed" />
    </el-tabs>

    <el-table :data="inquiries" v-loading="loading" stripe>
      <el-table-column prop="inquiry_no" label="询价单号" width="200" />
      <el-table-column prop="cargo_name" label="货物" width="120" />
      <el-table-column prop="weight_ton" label="重量(吨)" width="100" />
      <el-table-column label="起→终" width="180">
        <template #default="{ row }">
          {{ row.origin_city }} → {{ row.dest_city }}
        </template>
      </el-table-column>
      <el-table-column prop="desired_price" label="期望价(元/吨)" width="120" />
      <el-table-column prop="quotation_count" label="报价数" width="80" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="发布时间" width="180">
        <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="180">
        <template #default="{ row }">
          <el-button size="small" @click="$router.push(`/inquiries/${row.id}`)">详情</el-button>
          <el-button
            v-if="row.status === 'accepted'"
            size="small" type="warning"
            @click="cancelAccept(row)"
          >
            取消接受
          </el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-empty v-if="!loading && inquiries.length === 0" description="暂无询价记录" />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { inquiryApi } from '@/api'
import type { InquiryItem } from '@/types'

const loading = ref(false)
const inquiries = ref<InquiryItem[]>([])
const activeTab = ref('')

onMounted(() => { fetchList() })

async function fetchList() {
  loading.value = true
  try {
    const params: any = {}
    if (activeTab.value) params.status = activeTab.value
    const res = await inquiryApi.list(params)
    inquiries.value = res as any
  } catch { /* ignore */ }
  finally { loading.value = false }
}

async function cancelAccept(row: InquiryItem) {
  try {
    await ElMessageBox.confirm(
      `确定要取消"${row.cargo_name}"的已接受报价吗？运输订单将被取消，询价单恢复为报价中。`,
      '确认取消接受',
      { type: 'warning', confirmButtonText: '确定取消', cancelButtonText: '保留' }
    )
  } catch { return }

  try {
    await inquiryApi.cancelAccept(row.id)
    ElMessage.success('已取消接受，询价单恢复为报价中')
    await fetchList()
  } catch { /* ignore */ }
}

function statusType(s: string) {
  const m: Record<string, string> = { open: 'warning', bidding: 'primary', accepted: 'success', closed: 'info' }
  return m[s] || 'info'
}
function statusLabel(s: string) {
  const m: Record<string, string> = { open: '待报价', bidding: '报价中', accepted: '已接受', closed: '已关闭' }
  return m[s] || s
}
function formatDate(d: string) {
  if (!d) return ''
  return new Date(d).toLocaleString('zh-CN')
}
</script>

<style scoped lang="scss">
.inquiry-list-page { max-width: 1200px; margin: 0 auto; }
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  h2 { font-size: 20px; font-weight: 600; }
}
</style>
