<template>
  <div class="approval-list-page">
    <h2>✅ 订单审核</h2>
    <p class="subtitle">多级审核流程，确保大额订单的准确性与合规性</p>

    <!-- 统计卡片 -->
    <el-row :gutter="16" style="margin-bottom:20px;">
      <el-col :span="6" v-for="card in statCards" :key="card.key">
        <el-card shadow="hover" :body-style="{ padding: '20px' }">
          <div class="stat-card">
            <span class="stat-icon">{{ card.icon }}</span>
            <div>
              <div class="stat-num">{{ card.count }}</div>
              <div class="stat-label">{{ card.label }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 筛选 -->
    <el-radio-group v-model="statusFilter" @change="fetchList" style="margin-bottom:16px;">
      <el-radio-button value="">全部</el-radio-button>
      <el-radio-button value="pending">待审核</el-radio-button>
      <el-radio-button value="level1_ok">一级已通过</el-radio-button>
      <el-radio-button value="approved">已通过</el-radio-button>
      <el-radio-button value="rejected">已驳回</el-radio-button>
    </el-radio-group>

    <el-table :data="approvals" v-loading="loading" stripe @row-click="goDetail" style="cursor:pointer;">
      <el-table-column prop="target_no" label="订单号" width="180" />
      <el-table-column label="金额" width="130">
        <template #default="{ row }">
          <strong style="color:var(--color-primary);">¥{{ (row.total_cost || 0).toLocaleString() }}</strong>
        </template>
      </el-table-column>
      <el-table-column prop="submitter_name" label="提交人" width="150" />
      <el-table-column label="当前进度" width="180">
        <template #default="{ row }">
          <el-steps :active="approvalStepActive(row)" finish-status="success" align-center>
            <el-step title="一级" />
            <el-step title="二级" />
          </el-steps>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusTagType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="提交时间" width="170">
        <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="100">
        <template #default="{ row }">
          <el-button size="small" type="primary" @click.stop="goDetail(row)">审核</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-empty v-if="!loading && approvals.length === 0" description="暂无审核记录" />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { approvalApi } from '@/api'

const router = useRouter()
const loading = ref(false)
const approvals = ref<any[]>([])
const statusFilter = ref('')

onMounted(() => { fetchList() })

async function fetchList() {
  loading.value = true
  try {
    const params: any = {}
    if (statusFilter.value) params.status = statusFilter.value
    approvals.value = (await approvalApi.list(params) as any) || []
  } catch { approvals.value = [] }
  finally { loading.value = false }
}

const statCards = computed(() => {
  const all = approvals.value
  return [
    { key: 'total', icon: '📋', count: all.length, label: '全部审核' },
    { key: 'pending', icon: '⏳', count: all.filter(a => a.status === 'pending' || a.status === 'level1_ok').length, label: '待审核' },
    { key: 'approved', icon: '✅', count: all.filter(a => a.status === 'approved').length, label: '已通过' },
    { key: 'rejected', icon: '❌', count: all.filter(a => a.status === 'rejected').length, label: '已驳回' },
  ]
})

function approvalStepActive(row: any) {
  if (row.status === 'rejected') return -1
  if (row.status === 'approved') return 2
  if (row.status === 'level1_ok') return 1
  return 0
}

function statusTagType(s: string) {
  const m: Record<string, string> = {
    pending: 'warning', level1_ok: 'primary', approved: 'success', rejected: 'danger',
  }
  return m[s] || 'info'
}

function statusLabel(s: string) {
  const m: Record<string, string> = {
    pending: '待审核', level1_ok: '一级通过', approved: '已通过', rejected: '已驳回',
  }
  return m[s] || s
}

function goDetail(row: any) { router.push(`/approvals/${row.id}`) }
function formatDate(d: string) { return d ? new Date(d).toLocaleString('zh-CN') : '' }
</script>

<style scoped lang="scss">
.approval-list-page { max-width: 1200px; margin: 0 auto; }
.subtitle { color: var(--color-text-secondary); margin: 4px 0 20px; }
.stat-card { display: flex; align-items: center; gap: 14px; }
.stat-icon { font-size: 32px; }
.stat-num { font-size: 24px; font-weight: 700; color: var(--color-primary); }
.stat-label { font-size: 13px; color: var(--color-text-secondary); }
</style>
