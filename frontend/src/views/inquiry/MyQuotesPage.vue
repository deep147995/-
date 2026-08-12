<template>
  <div class="my-quotes-page">
    <h2>我的报价</h2>
    <p style="color:var(--color-text-secondary);margin-bottom:16px;">已提交的报价记录</p>

    <el-table :data="quotes" v-loading="loading" stripe>
      <el-table-column prop="carrier_name" label="承运人" width="180" />
      <el-table-column prop="price_per_ton" label="单价(元/吨)" width="120" />
      <el-table-column prop="total_price" label="总价" width="120" />
      <el-table-column prop="available_days" label="可执行天数" width="100" />
      <el-table-column prop="note" label="备注" min-width="200" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.status === 'accepted' ? 'success' : row.status === 'rejected' ? 'danger' : 'warning'" size="small">
            {{ row.status === 'pending' ? '待确认' : row.status === 'accepted' ? '已接受' : '已拒绝' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="报价时间" width="180">
        <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
      </el-table-column>
    </el-table>
    <el-empty v-if="!loading && quotes.length === 0" description="暂无报价记录" />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { quotationApi } from '@/api'
import type { QuotationItem } from '@/types'

const loading = ref(false)
const quotes = ref<QuotationItem[]>([])

onMounted(() => { fetchQuotes() })

async function fetchQuotes() {
  loading.value = true
  try {
    const res = await quotationApi.list()
    quotes.value = res as any
  } catch { /* ignore */ }
  finally { loading.value = false }
}

function formatDate(d: string) {
  if (!d) return ''
  return new Date(d).toLocaleString('zh-CN')
}
</script>

<style scoped lang="scss">
.my-quotes-page { max-width: 1200px; margin: 0 auto; }
h2 { font-size: 20px; font-weight: 600; }
</style>
