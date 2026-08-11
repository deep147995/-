<template>
  <div class="waybill-page">
    <h2 style="color:var(--color-text-light);margin-bottom:16px;">📜 "一单制"电子运单管理</h2>

    <!-- 运单列表 -->
    <div class="card-panel">
      <div class="card-title">运单列表</div>
      <el-table :data="waybills" size="small" stripe @row-click="selectWaybill">
        <el-table-column prop="waybill_no" label="运单号" width="160" />
        <el-table-column prop="shipper" label="托运人" width="180" />
        <el-table-column prop="consignee" label="收货人" width="180" />
        <el-table-column prop="mto" label="多式联运经营人" width="180" />
        <el-table-column prop="container_type" label="箱型" width="100" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'issued' ? 'success' : 'info'" size="small">{{ row.status === 'issued' ? '已签发' : row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="链上哈希" width="150">
          <template #default="{ row }">
            <code style="font-size:10px;color:var(--color-accent);">{{ row.hash_signature?.substring(0, 16) }}...</code>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 运单详情 -->
    <el-dialog v-model="detailVisible" title="运单详情" width="800px" v-if="detail">
      <el-descriptions :column="2" border size="small">
        <el-descriptions-item label="运单号">{{ detail.waybill_no }}</el-descriptions-item>
        <el-descriptions-item label="状态">{{ detail.status }}</el-descriptions-item>
        <el-descriptions-item label="托运人">{{ detail.shipper }}</el-descriptions-item>
        <el-descriptions-item label="收货人">{{ detail.consignee }}</el-descriptions-item>
        <el-descriptions-item label="多式联运经营人">{{ detail.mto }}</el-descriptions-item>
        <el-descriptions-item label="箱型">{{ detail.container_type }}</el-descriptions-item>
        <el-descriptions-item label="签发时间" :span="2">{{ detail.issued_at }}</el-descriptions-item>
      </el-descriptions>

      <!-- 路径序列 -->
      <div style="margin:16px 0;">
        <h4>全程路径及方式序列</h4>
        <el-timeline>
          <el-timeline-item v-for="(seg, i) in (detail.route_json || [])" :key="i" :timestamp="`${seg.from_node_name} → ${seg.to_node_name}`" placement="top">
            <el-tag :type="seg.mode === 'rail' ? '' : seg.mode === 'waterway' ? 'success' : 'warning'" size="small">
              {{ seg.mode === 'rail' ? '🚂铁路' : seg.mode === 'waterway' ? '🚢水运' : '🚚公路' }}
            </el-tag>
            <span style="margin-left:8px;font-size:12px;color:var(--color-text-muted);">{{ seg.distance_km }}km / {{ seg.time_h }}h / ¥{{ seg.cost?.toFixed(0) }}</span>
          </el-timeline-item>
        </el-timeline>
      </div>

      <!-- 区块链验证 -->
      <div style="margin-top:16px;padding:16px;background:rgba(240,165,0,0.05);border-radius:8px;border:1px solid var(--color-border);">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <div>
            <h4>🔗 区块链存证（模拟）</h4>
            <code style="font-size:10px;word-break:break-all;color:var(--color-accent);">{{ detail.hash_signature }}</code>
          </div>
          <el-button type="primary" @click="verifyHash" :loading="verifying">
            {{ verifyResult ? (verifyResult.verified ? '✅ 验证通过' : '❌ 验证失败') : '验证完整性' }}
          </el-button>
        </div>
        <el-alert v-if="verifyResult" :title="verifyResult.status" :type="verifyResult.verified ? 'success' : 'error'" :closable="false" style="margin-top:8px;" />
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { waybillApi } from '@/api'

const waybills = ref<any[]>([])
const detail = ref<any>(null)
const detailVisible = ref(false)
const verifying = ref(false)
const verifyResult = ref<any>(null)

onMounted(async () => {
  try {
    const list: any = await waybillApi.list()
    waybills.value = Array.isArray(list) ? list : []
  } catch (e) { /* ignore */ }
})

function selectWaybill(row: any) {
  detail.value = row
  detailVisible.value = true
  verifyResult.value = null
}

async function verifyHash() {
  if (!detail.value) return
  verifying.value = true
  try {
    verifyResult.value = await waybillApi.verify(detail.value.id)
  } catch (e) { /* ignore */ }
  finally { verifying.value = false }
}
</script>
