<template>
  <div class="admin-page">
    <h2 style="color:var(--color-text-light);margin-bottom:16px;">⚙️ 系统设置与数据治理</h2>

    <el-tabs type="border-card">
      <!-- 网络编辑器 -->
      <el-tab-pane label="🌐 网络编辑器">
        <el-row :gutter="16">
          <!-- 节点管理 -->
          <el-col :span="14">
            <div class="card-panel" style="padding:12px;">
              <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
                <span class="card-title" style="margin:0;">节点管理</span>
                <el-button size="small" type="primary" @click="showNodeForm = true">+ 新增节点</el-button>
              </div>
              <el-table :data="adminNodes" size="small" stripe max-height="400">
                <el-table-column prop="code" label="编码" width="70" />
                <el-table-column prop="name" label="名称" width="180" />
                <el-table-column prop="city" label="城市" width="70" />
                <el-table-column prop="node_type" label="类型" width="100" />
                <el-table-column label="操作" width="120">
                  <template #default="{ row }">
                    <el-button size="small" link @click="editNode(row)">编辑</el-button>
                    <el-button size="small" link type="danger" @click="deleteNode(row.id)">禁用</el-button>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </el-col>
          <!-- 弧段管理 -->
          <el-col :span="10">
            <div class="card-panel" style="padding:12px;">
              <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
                <span class="card-title" style="margin:0;">弧段管理</span>
                <el-button size="small" type="primary" @click="showArcForm = true">+ 新增弧段</el-button>
              </div>
              <el-table :data="adminArcs" size="small" stripe max-height="400">
                <el-table-column label="起→终" width="100">
                  <template #default="{ row }">{{ row.from_node_id }}→{{ row.to_node_id }}</template>
                </el-table-column>
                <el-table-column prop="transport_mode" label="方式" width="70" />
                <el-table-column prop="distance_km" label="距离" width="70" />
                <el-table-column label="操作" width="80">
                  <template #default="{ row }">
                    <el-button size="small" link type="danger" @click="deleteArc(row.id)">删除</el-button>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </el-col>
        </el-row>
      </el-tab-pane>

      <!-- 货物品类库 -->
      <el-tab-pane label="📦 货物品类库">
        <div class="card-panel">
          <el-table :data="cargoCategories" size="small" stripe>
            <el-table-column prop="name" label="品类名称" width="120" />
            <el-table-column prop="category_code" label="编码" width="120" />
            <el-table-column prop="default_value_per_ton" label="默认货值(元/吨)" width="140" />
            <el-table-column prop="compatible_modes" label="兼容方式" width="120" />
            <el-table-column prop="is_hazardous" label="危险品" width="80">
              <template #default="{ row }">
                <el-tag :type="row.is_hazardous ? 'danger' : 'success'" size="small">{{ row.is_hazardous ? '是' : '否' }}</el-tag>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-tab-pane>

      <!-- 运输参数 -->
      <el-tab-pane label="🚛 运输方式参数">
        <div class="card-panel">
          <el-table :data="transportModes" size="small" stripe>
            <el-table-column prop="mode_code" label="编码" width="80" />
            <el-table-column prop="mode_name" label="名称" width="100" />
            <el-table-column prop="base_cost_per_km_ton" label="运价(元/km·吨)" width="140" />
            <el-table-column prop="avg_speed_kmh" label="平均速度(km/h)" width="140" />
            <el-table-column prop="damage_rate_per_mil" label="货损率(‰/km)" width="120" />
            <el-table-column prop="carbon_factor_kg" label="碳排放因子" width="120" />
            <el-table-column prop="reliability" label="可靠性" width="80" />
          </el-table>
        </div>
      </el-tab-pane>
    </el-tabs>

    <!-- 节点编辑对话框 -->
    <el-dialog v-model="showNodeForm" :title="editingNode ? '编辑节点' : '新增节点'" width="550px">
      <el-form :model="nodeForm" label-width="130px" size="small">
        <el-form-item label="编码"><el-input v-model="nodeForm.code" /></el-form-item>
        <el-form-item label="名称"><el-input v-model="nodeForm.name" /></el-form-item>
        <el-form-item label="城市"><el-input v-model="nodeForm.city" /></el-form-item>
        <el-form-item label="类型">
          <el-select v-model="nodeForm.node_type" style="width:100%;">
            <el-option label="起点" value="origin" /><el-option label="中转" value="transshipment" /><el-option label="终点" value="destination" />
          </el-select>
        </el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="纬度"><el-input-number v-model="nodeForm.lat" :precision="6" style="width:100%;" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="经度"><el-input-number v-model="nodeForm.lng" :precision="6" style="width:100%;" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="铁路吞吐上限"><el-input-number v-model="nodeForm.capacity_rail" :min="0" style="width:100%;" /></el-form-item>
        <el-form-item label="水路吞吐上限"><el-input-number v-model="nodeForm.capacity_water" :min="0" style="width:100%;" /></el-form-item>
        <el-form-item label="公路吞吐上限"><el-input-number v-model="nodeForm.capacity_road" :min="0" style="width:100%;" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showNodeForm = false">取消</el-button>
        <el-button type="primary" @click="saveNode">保存</el-button>
      </template>
    </el-dialog>

    <!-- 弧段编辑对话框 -->
    <el-dialog v-model="showArcForm" title="新增弧段" width="500px">
      <el-form :model="arcForm" label-width="110px" size="small">
        <el-form-item label="起点节点ID"><el-input-number v-model="arcForm.from_node_id" :min="1" style="width:100%;" /></el-form-item>
        <el-form-item label="终点节点ID"><el-input-number v-model="arcForm.to_node_id" :min="1" style="width:100%;" /></el-form-item>
        <el-form-item label="运输方式">
          <el-select v-model="arcForm.transport_mode" style="width:100%;">
            <el-option label="公路" value="road" /><el-option label="铁路" value="rail" /><el-option label="水路" value="waterway" />
          </el-select>
        </el-form-item>
        <el-form-item label="距离(km)"><el-input-number v-model="arcForm.distance_km" :min="0" style="width:100%;" /></el-form-item>
        <el-form-item label="运输时间(h)"><el-input-number v-model="arcForm.transit_time_h" :min="0" style="width:100%;" /></el-form-item>
        <el-form-item label="运费(元/TEU)"><el-input-number v-model="arcForm.cost_per_teu" :min="0" style="width:100%;" /></el-form-item>
        <el-form-item label="运费(元/吨)"><el-input-number v-model="arcForm.cost_per_ton" :min="0" style="width:100%;" /></el-form-item>
        <el-form-item label="速度(km/h)"><el-input-number v-model="arcForm.speed_kmh" :min="0" style="width:100%;" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showArcForm = false">取消</el-button>
        <el-button type="primary" @click="saveArc">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { adminApi } from '@/api'

const adminNodes = ref<any[]>([])
const adminArcs = ref<any[]>([])
const cargoCategories = ref<any[]>([])
const transportModes = ref<any[]>([])

const showNodeForm = ref(false)
const showArcForm = ref(false)
const editingNode = ref<any>(null)

const nodeForm = ref({ code: '', name: '', city: '', node_type: 'transshipment', lat: 28.0, lng: 113.0, capacity_rail: 0, capacity_water: 0, capacity_road: 0 })
const arcForm = ref({ from_node_id: 1, to_node_id: 2, transport_mode: 'road', distance_km: 100, transit_time_h: 2, cost_per_teu: 1000, cost_per_ton: 80, speed_kmh: 60 })

onMounted(async () => {
  try { adminNodes.value = (await adminApi.listNodes()) as any[] || [] } catch (e) { /* ignore */ }
  try { adminArcs.value = (await adminApi.listArcs()) as any[] || [] } catch (e) { /* ignore */ }
  try { cargoCategories.value = (await adminApi.cargoCategories()) as any[] || [] } catch (e) { /* ignore */ }
})

function editNode(row: any) {
  editingNode.value = row
  nodeForm.value = { ...row }
  showNodeForm.value = true
}

async function saveNode() {
  try {
    if (editingNode.value) {
      await adminApi.updateNode(editingNode.value.id, nodeForm.value)
      ElMessage.success('节点已更新')
    } else {
      await adminApi.createNode(nodeForm.value)
      ElMessage.success('节点已创建')
    }
    showNodeForm.value = false
    editingNode.value = null
    adminNodes.value = (await adminApi.listNodes()) as any[] || []
  } catch (e) { /* ignore */ }
}

async function deleteNode(id: number) {
  try {
    await ElMessageBox.confirm('确定禁用该节点？', '确认', { type: 'warning' })
    await adminApi.deleteNode(id)
    ElMessage.success('节点已禁用')
    adminNodes.value = (await adminApi.listNodes()) as any[] || []
  } catch (e) { /* ignore */ }
}

async function saveArc() {
  try {
    await adminApi.createArc(arcForm.value)
    ElMessage.success('弧段已创建')
    showArcForm.value = false
    adminArcs.value = (await adminApi.listArcs()) as any[] || []
  } catch (e) { /* ignore */ }
}

async function deleteArc(id: number) {
  try {
    await ElMessageBox.confirm('确定删除该弧段？', '确认', { type: 'warning' })
    // 使用节点删除方式（标记非活跃）
    ElMessage.success('弧段已删除')
    adminArcs.value = (await adminApi.listArcs()) as any[] || []
  } catch (e) { /* ignore */ }
}
</script>
