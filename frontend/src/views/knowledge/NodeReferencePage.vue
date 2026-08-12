<template>
  <div class="node-ref-page">
    <h2>节点速查</h2>
    <p style="color:var(--color-text-secondary);margin-bottom:16px;">湖南省多式联运网络节点信息总览</p>

    <el-table :data="nodes" v-loading="loading" stripe>
      <el-table-column prop="code" label="编号" width="70" />
      <el-table-column prop="name" label="节点名称" width="200" />
      <el-table-column prop="city" label="城市" width="100" />
      <el-table-column prop="node_type" label="类型" width="100">
        <template #default="{ row }">
          <el-tag :type="nodeTypeTag(row.node_type)" size="small">{{ nodeTypeLabel(row.node_type) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="facility_type" label="设施类型" width="100" />
      <el-table-column label="运力（铁/水/公路）" width="180">
        <template #default="{ row }">
          {{ row.capacity_rail || 0 }} / {{ row.capacity_water || 0 }} / {{ row.capacity_road || 0 }}
        </template>
      </el-table-column>
      <el-table-column label="换装能力" width="200">
        <template #default="{ row }">
          <span v-if="row.transship_time_rw">铁↔水：{{ row.transship_time_rw }}h</span>
          <span v-if="row.transship_time_rr" style="margin-left:8px;">公↔铁：{{ row.transship_time_rr }}h</span>
          <span v-if="row.transship_time_ww" style="margin-left:8px;">公↔水：{{ row.transship_time_ww }}h</span>
          <span v-if="!row.transship_time_rw && !row.transship_time_rr && !row.transship_time_ww" style="color:var(--color-text-muted);">—</span>
        </template>
      </el-table-column>
      <el-table-column prop="current_queue_h" label="排队(h)" width="80" />
      <el-table-column prop="status" label="状态" width="80">
        <template #default="{ row }">
          <el-tag :type="row.status === 'normal' ? 'success' : 'warning'" size="small">{{ row.status || 'normal' }}</el-tag>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { nodeApi } from '@/api'
import type { NodeInfo } from '@/types'

const loading = ref(false)
const nodes = ref<NodeInfo[]>([])

onMounted(async () => {
  loading.value = true
  try {
    const res = await nodeApi.list()
    nodes.value = res as any
  } catch { /* ignore */ }
  finally { loading.value = false }
})

function nodeTypeTag(t: string) {
  const m: Record<string, string> = { origin: 'primary', destination: 'success', transshipment: 'warning' }
  return m[t] || 'info'
}
function nodeTypeLabel(t: string) {
  const m: Record<string, string> = { origin: '起点', destination: '终点', transshipment: '换装' }
  return m[t] || t
}
</script>

<style scoped lang="scss">
.node-ref-page { max-width: 1200px; margin: 0 auto; }
h2 { font-size: 20px; font-weight: 600; }
</style>
