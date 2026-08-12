<template>
  <div class="bulk-order-page">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
      <h2 style="color:var(--color-text-light);">📦 大宗货物订单管理</h2>
      <el-button type="primary" @click="showDialog = true">
        <el-icon><Plus /></el-icon> 创建大宗订单
      </el-button>
    </div>

    <!-- 搜索栏 -->
    <div class="card-panel" style="padding:12px 16px;">
      <el-form :inline="true" :model="filters">
        <el-form-item label="状态">
          <el-select v-model="filters.status" placeholder="全部" clearable style="width:130px;">
            <el-option label="待优化" value="pending" />
            <el-option label="已优化" value="optimized" />
          </el-select>
        </el-form-item>
        <el-form-item label="商品类型">
          <el-select v-model="filters.commodity" placeholder="全部" clearable style="width:130px;">
            <el-option label="矿石" value="矿石" />
            <el-option label="煤炭" value="煤炭" />
            <el-option label="粮食" value="粮食" />
          </el-select>
        </el-form-item>
        <el-form-item label="搜索">
          <el-input v-model="filters.keyword" placeholder="订单号/货物名" clearable style="width:200px;" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadOrders">查询</el-button>
          <el-button @click="filters = {}; loadOrders()">重置</el-button>
        </el-form-item>
      </el-form>
    </div>

    <!-- 订单表格 -->
    <div class="card-panel">
      <el-table :data="orders" stripe size="small" highlight-current-row>
        <el-table-column prop="order_no" label="订单号" width="150" />
        <el-table-column prop="cargo_name" label="货物名称" width="120" />
        <el-table-column prop="commodity_type" label="商品类型" width="90">
          <template #default="{ row }">
            <el-tag size="small" type="warning">{{ row.commodity_type || '未分类' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="weight_ton" label="重量(吨)" width="100" />
        <el-table-column prop="batch_size_ton" label="批次量(吨)" width="110" />
        <el-table-column prop="transship_limit" label="换装上限" width="90" />
        <el-table-column prop="time_window_h" label="时效(h)" width="80" />
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.status === 'optimized' ? 'success' : 'warning'" size="small">
              {{ row.status === 'optimized' ? '已优化' : '待优化' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" link @click.stop="$router.push(`/bulk/optimization?orderId=${row.id}`)">优化</el-button>
            <el-button size="small" link @click.stop="$router.push(`/bulk/results?orderId=${row.id}`)">结果</el-button>
            <el-button size="small" link @click.stop="deleteOrder(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 创建订单对话框 -->
    <el-dialog v-model="showDialog" title="创建大宗货物订单" width="600px" destroy-on-close>
      <el-form :model="form" label-width="120px">
        <el-form-item label="货物名称" required>
          <el-input v-model="form.cargo_name" placeholder="如：煤炭、铁矿石" />
        </el-form-item>
        <el-form-item label="商品类型" required>
          <el-select v-model="form.commodity_type" placeholder="选择商品类型" style="width:100%;">
            <el-option label="矿石" value="矿石" />
            <el-option label="煤炭" value="煤炭" />
            <el-option label="粮食" value="粮食" />
          </el-select>
        </el-form-item>
        <el-form-item label="重量(吨)" required>
          <el-input-number v-model="form.weight_ton" :min="1" :max="100000" style="width:100%;" />
        </el-form-item>
        <el-form-item label="批次运输量(吨)">
          <el-input-number v-model="form.batch_size_ton" :min="1" :max="10000" style="width:100%;" />
        </el-form-item>
        <el-form-item label="体积(TEU)">
          <el-input-number v-model="form.volume_teu" :min="0" :max="5000" style="width:100%;" />
        </el-form-item>
        <el-form-item label="货值(元/吨)">
          <el-input-number v-model="form.value_per_ton" :min="0" :max="100000" style="width:100%;" />
        </el-form-item>
        <el-form-item label="起点" required>
          <el-select v-model="form.origin_node_id" placeholder="选择起运节点" filterable style="width:100%;">
            <el-option v-for="n in nodeOptions" :key="n.value" :label="n.label" :value="n.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="终点" required>
          <el-select v-model="form.destination_node_id" placeholder="选择目的节点" filterable style="width:100%;">
            <el-option v-for="n in nodeOptions" :key="n.value" :label="n.label" :value="n.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="最大换装次数" required>
          <el-input-number v-model="form.transship_limit" :min="0" :max="5" style="width:100%;" />
        </el-form-item>
        <el-form-item label="时效窗口(h)" required>
          <el-input-number v-model="form.time_window_h" :min="1" :max="720" style="width:100%;" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" @click="createOrder" :loading="creating">确认创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { bulkOrderApi, refApi } from '@/api'

const orders = ref<any[]>([])
const showDialog = ref(false)
const creating = ref(false)
const filters = ref<any>({})
const nodeOptions = ref<any[]>([])

const form = ref({
  cargo_name: '', commodity_type: '矿石',
  weight_ton: 500, batch_size_ton: 100, volume_teu: 25, value_per_ton: 800,
  origin_node_id: 1, destination_node_id: 10,
  transship_limit: 2, time_window_h: 120,
})

onMounted(async () => {
  await loadOrders()
  try { nodeOptions.value = (await refApi.nodes()) as any || [] } catch (e) { /* ignore */ }
})

async function loadOrders() {
  try {
    const res: any = await bulkOrderApi.list({ ...filters.value, page_size: 50 })
    orders.value = Array.isArray(res) ? res : []
  } catch (e) { orders.value = [] }
}

async function createOrder() {
  if (!form.value.cargo_name || !form.value.origin_node_id || !form.value.destination_node_id) {
    ElMessage.warning('请填写必填项'); return
  }
  creating.value = true
  try {
    await bulkOrderApi.create(form.value)
    ElMessage.success('大宗订单创建成功！')
    showDialog.value = false
    form.value.cargo_name = ''
    await loadOrders()
  } catch (e) { /* handled by interceptor */ }
  finally { creating.value = false }
}

async function deleteOrder(id: number) {
  try {
    await ElMessageBox.confirm('确定删除该订单？', '确认', { type: 'warning' })
    await bulkOrderApi.delete(id)
    ElMessage.success('已删除')
    await loadOrders()
  } catch (e) { /* cancelled */ }
}
</script>
