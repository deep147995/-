<template>
  <div class="order-manager">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
      <h2 style="color:var(--color-text-light);">📋 订单管理</h2>
      <el-button type="primary" @click="showDialog = true">
        <el-icon><Plus /></el-icon> 创建订单
      </el-button>
    </div>

    <!-- 搜索栏 -->
    <div class="card-panel" style="padding:12px 16px;">
      <el-form :inline="true" :model="filters">
        <el-form-item label="状态">
          <el-select v-model="filters.status" placeholder="全部" clearable style="width:130px;">
            <el-option label="待优化" value="pending" />
            <el-option label="已优化" value="optimized" />
            <el-option label="执行中" value="executing" />
            <el-option label="已完成" value="completed" />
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
      <el-table :data="orders" stripe size="small" @row-click="selectOrder" highlight-current-row>
        <el-table-column prop="order_no" label="订单号" width="160" />
        <el-table-column prop="cargo_name" label="货物名称" width="130" />
        <el-table-column prop="weight_ton" label="重量(吨)" width="90" />
        <el-table-column prop="value_per_ton" label="货值(元/吨)" width="110" />
        <el-table-column prop="origin_name" label="起点" width="160" />
        <el-table-column prop="destination_name" label="终点" width="160" />
        <el-table-column prop="time_window_h" label="时效(h)" width="80" />
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.status === 'optimized' ? 'success' : row.status === 'pending' ? 'warning' : 'info'" size="small">
              {{ row.status === 'pending' ? '待优化' : row.status === 'optimized' ? '已优化' : row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" link @click.stop="$router.push(`/optimization?orderId=${row.id}`)">优化</el-button>
            <el-button size="small" link @click.stop="deleteOrder(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 创建订单对话框 -->
    <el-dialog v-model="showDialog" title="创建新订单" width="600px" destroy-on-close>
      <el-form :model="form" label-width="110px">
        <el-form-item label="货物名称" required>
          <el-input v-model="form.cargo_name" placeholder="如：锌锭、铜材" />
        </el-form-item>
        <el-form-item label="货物品类">
          <el-select v-model="form.cargo_category_id" placeholder="选择品类" style="width:100%;" @change="onCargoChange">
            <el-option v-for="c in cargoTypes" :key="c.value" :label="c.label" :value="c.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="重量(吨)" required>
          <el-input-number v-model="form.weight_ton" :min="1" :max="10000" style="width:100%;" />
        </el-form-item>
        <el-form-item label="体积(TEU)">
          <el-input-number v-model="form.volume_teu" :min="0" :max="500" style="width:100%;" />
        </el-form-item>
        <el-form-item label="货值(元/吨)" required>
          <el-input-number v-model="form.value_per_ton" :min="100" :max="1000000" :step="1000" style="width:100%;" />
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
        <el-form-item label="时效窗口(h)" required>
          <el-input-number v-model="form.time_window_h" :min="1" :max="720" style="width:100%;" />
        </el-form-item>
        <el-form-item label="紧急订单">
          <el-switch v-model="form.is_urgent" />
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
import { orderApi, refApi } from '@/api'

const orders = ref<any[]>([])
const showDialog = ref(false)
const creating = ref(false)
const filters = ref<any>({})
const cargoTypes = ref<any[]>([])
const nodeOptions = ref<any[]>([])

const form = ref({
  cargo_name: '', cargo_category_id: null as any,
  weight_ton: 100, volume_teu: 5, value_per_ton: 22000,
  origin_node_id: 1, destination_node_id: 16,
  time_window_h: 72, is_urgent: false,
})

onMounted(async () => {
  await loadOrders()
  try { cargoTypes.value = (await refApi.cargoTypes()) as any[] || [] } catch (e) { /* ignore */ }
  try { nodeOptions.value = (await refApi.nodes()) as any[] || [] } catch (e) { /* ignore */ }
})

async function loadOrders() {
  try {
    const res: any = await orderApi.list({ ...filters.value, page_size: 50 })
    orders.value = Array.isArray(res) ? res : []
  } catch (e) { orders.value = [] }
}

function onCargoChange(val: number) {
  const cat = cargoTypes.value.find((c: any) => c.value === val)
  if (cat) form.value.value_per_ton = cat.default_value || 22000
}

function selectOrder(row: any) { /* 选中效果 */ }

async function createOrder() {
  if (!form.value.cargo_name || !form.value.origin_node_id || !form.value.destination_node_id) {
    ElMessage.warning('请填写必填项'); return
  }
  creating.value = true
  try {
    await orderApi.create(form.value)
    ElMessage.success('订单创建成功！')
    showDialog.value = false
    form.value.cargo_name = ''
    await loadOrders()
  } catch (e) { /* handled by interceptor */ }
  finally { creating.value = false }
}

async function deleteOrder(id: number) {
  try {
    await ElMessageBox.confirm('确定删除该订单？', '确认', { type: 'warning' })
    await orderApi.delete(id)
    ElMessage.success('已删除')
    await loadOrders()
  } catch (e) { /* cancelled or error */ }
}
</script>
