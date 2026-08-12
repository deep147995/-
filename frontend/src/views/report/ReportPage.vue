<template>
  <div class="report-page">
    <h2>📊 报告导出</h2>
    <p class="subtitle">生成订单信息报告，支持 Excel 格式导出</p>

    <el-tabs v-model="activeTab">
      <!-- 订单报表 -->
      <el-tab-pane label="订单明细报表" name="orders">
        <el-card shadow="never">
          <el-form :model="filter" inline>
            <el-form-item label="开始日期">
              <el-date-picker v-model="filter.start_date" type="date" placeholder="选择日期"
                              value-format="YYYY-MM-DD" style="width:160px;" />
            </el-form-item>
            <el-form-item label="结束日期">
              <el-date-picker v-model="filter.end_date" type="date" placeholder="选择日期"
                              value-format="YYYY-MM-DD" style="width:160px;" />
            </el-form-item>
            <el-form-item label="状态">
              <el-select v-model="filter.status" clearable placeholder="全部" style="width:120px;">
                <el-option label="待发运" value="pending" />
                <el-option label="运输中" value="in_transit" />
                <el-option label="已送达" value="delivered" />
                <el-option label="已完成" value="completed" />
              </el-select>
            </el-form-item>
            <el-form-item label="货物类型">
              <el-select v-model="filter.cargo_type" clearable placeholder="全部" style="width:130px;">
                <el-option label="普通货物" value="general" />
                <el-option label="有色金属" value="nonferrous" />
                <el-option label="机械设备" value="machinery" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="previewing" @click="doPreview">预览数据</el-button>
              <el-button type="success" :loading="exporting" @click="doExport">
                <el-icon><Download /></el-icon> 导出 Excel
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>

        <!-- 预览表格 -->
        <div v-if="previewData" style="margin-top:16px;">
          <el-alert type="info" :closable="false" style="margin-bottom:12px;">
            共 {{ previewData.total_records }} 条记录 | 总运量 {{ previewData.total_weight }} 吨 | 总运费 ¥{{ previewData.total_cost.toLocaleString() }}
          </el-alert>
          <el-table :data="previewData.rows" stripe border max-height="500" size="small">
            <el-table-column prop="shipment_no" label="订单号" width="160" />
            <el-table-column prop="shipper_name" label="托运方" width="120" />
            <el-table-column prop="carrier_name" label="承运方" width="120" />
            <el-table-column label="起→终" width="150">
              <template #default="{ row }">{{ row.origin }} → {{ row.dest }}</template>
            </el-table-column>
            <el-table-column prop="cargo_name" label="货物" width="100" />
            <el-table-column prop="weight_ton" label="重量(吨)" width="90" />
            <el-table-column label="总费用" width="110">
              <template #default="{ row }">¥{{ (row.total_cost || 0).toLocaleString() }}</template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="80" />
            <el-table-column prop="created_at" label="创建时间" width="170">
              <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
            </el-table-column>
          </el-table>
        </div>
      </el-tab-pane>

      <!-- 月度汇总 -->
      <el-tab-pane label="月度运营汇总" name="summary">
        <el-card shadow="never">
          <el-form :model="summaryFilter" inline>
            <el-form-item label="年份">
              <el-input-number v-model="summaryFilter.year" :min="2024" :max="2030" style="width:120px;" />
            </el-form-item>
            <el-form-item label="月份">
              <el-select v-model="summaryFilter.month" clearable placeholder="选择月份" style="width:120px;">
                <el-option v-for="m in 12" :key="m" :label="m + '月'" :value="m" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="success" :loading="exporting2" @click="doExportSummary">
                <el-icon><Download /></el-icon> 导出汇总报告
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>
        <div style="margin-top:16px;color:var(--color-text-secondary);">
          <p>📋 月度汇总包含：核心运营指标、热门线路 TOP5、货物类型分布</p>
          <p>📌 适合管理层的月度经营分析报告</p>
        </div>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import { reportApi } from '@/api'

const activeTab = ref('orders')
const previewing = ref(false)
const exporting = ref(false)
const exporting2 = ref(false)
const previewData = ref<any>(null)

const filter = reactive({
  start_date: '',
  end_date: '',
  status: '',
  cargo_type: '',
})

const summaryFilter = reactive({
  year: new Date().getFullYear(),
  month: new Date().getMonth() + 1,
})

async function doPreview() {
  previewing.value = true
  try {
    const params: any = {}
    if (filter.start_date) params.start_date = filter.start_date
    if (filter.end_date) params.end_date = filter.end_date
    if (filter.status) params.status = filter.status
    if (filter.cargo_type) params.cargo_type = filter.cargo_type
    previewData.value = await reportApi.previewOrders(params)
  } catch { previewData.value = null }
  finally { previewing.value = false }
}

async function doExport() {
  exporting.value = true
  try {
    const params: any = {}
    if (filter.start_date) params.start_date = filter.start_date
    if (filter.end_date) params.end_date = filter.end_date
    if (filter.status) params.status = filter.status
    if (filter.cargo_type) params.cargo_type = filter.cargo_type

    const res: any = await reportApi.exportOrders(params)
    const blob = new Blob([res.data], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `订单报表_${new Date().toISOString().slice(0, 10)}.xlsx`
    a.click()
    window.URL.revokeObjectURL(url)
    ElMessage.success('报表已下载')
  } catch { /* ignore */ }
  finally { exporting.value = false }
}

async function doExportSummary() {
  exporting2.value = true
  try {
    const res: any = await reportApi.exportSummary({ year: summaryFilter.year, month: summaryFilter.month })
    const blob = new Blob([res.data], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `运营汇总_${summaryFilter.year}年${summaryFilter.month}月.xlsx`
    a.click()
    window.URL.revokeObjectURL(url)
    ElMessage.success('汇总报告已下载')
  } catch { /* ignore */ }
  finally { exporting2.value = false }
}

function formatDate(d: string) {
  if (!d) return ''
  return new Date(d).toLocaleString('zh-CN')
}
</script>

<style scoped lang="scss">
.report-page { max-width: 1200px; margin: 0 auto; }
.subtitle { color: var(--color-text-secondary); margin: 4px 0 20px; }
</style>
