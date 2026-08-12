<template>
  <div class="inquiry-form-page">
    <el-page-header @back="$router.back()" content="发布询价单" />
    <div class="card-panel" style="margin-top:16px; max-width:680px;">
      <el-form :model="form" label-width="100px" size="large" @submit.prevent="handleSubmit">
        <el-form-item label="货物名称" required>
          <el-input v-model="form.cargo_name" placeholder="如：锌锭、煤炭、工程机械" />
        </el-form-item>
        <el-form-item label="货物品类">
          <el-select v-model="form.cargo_type" style="width:100%;">
            <el-option label="普通大宗" value="general" />
            <el-option label="有色金属" value="nonferrous" />
            <el-option label="大型机械" value="machinery" />
          </el-select>
        </el-form-item>
        <el-form-item label="重量(吨)" required>
          <el-input-number v-model="form.weight_ton" :min="1" :max="100000" style="width:100%;" />
        </el-form-item>
        <el-form-item label="起点城市" required>
          <el-input v-model="form.origin_city" placeholder="如：郴州市" />
        </el-form-item>
        <el-form-item label="终点城市" required>
          <el-input v-model="form.dest_city" placeholder="如：上海市" />
        </el-form-item>
        <el-form-item label="期望价格">
          <el-input-number v-model="form.desired_price" :min="0" style="width:100%;" placeholder="元/吨（选填）" />
        </el-form-item>
        <el-form-item label="期望时效">
          <el-input-number v-model="form.desired_time_h" :min="0" style="width:100%;" placeholder="小时（选填）" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="submitting" @click="handleSubmit" style="width:100%;">
            发布询价
          </el-button>
        </el-form-item>
      </el-form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { inquiryApi } from '@/api'

const route = useRoute()
const router = useRouter()
const submitting = ref(false)

const form = reactive({
  cargo_name: '',
  cargo_type: 'general',
  weight_ton: 100,
  origin_city: '',
  dest_city: '',
  origin_node_id: null as number | null,
  dest_node_id: null as number | null,
  desired_price: null as number | null,
  desired_time_h: null as number | null,
  route_ref: {} as any,
})

onMounted(() => {
  form.origin_city = (route.query.origin_city as string) || ''
  form.dest_city = (route.query.dest_city as string) || ''
  if (route.query.total_cost_per_ton) {
    form.desired_price = Number(route.query.total_cost_per_ton)
  }
  if (route.query.total_time_h) {
    form.desired_time_h = Number(route.query.total_time_h)
  }
  try {
    if (route.query.path_nodes) form.route_ref.path_nodes = JSON.parse(route.query.path_nodes as string)
    if (route.query.mode_sequence) form.route_ref.mode_sequence = JSON.parse(route.query.mode_sequence as string)
  } catch { /* ignore */ }
})

async function handleSubmit() {
  if (!form.cargo_name || !form.origin_city || !form.dest_city || !form.weight_ton) {
    ElMessage.warning('请填写必填项')
    return
  }
  submitting.value = true
  try {
    await inquiryApi.create({
      cargo_name: form.cargo_name,
      cargo_type: form.cargo_type,
      weight_ton: form.weight_ton,
      origin_city: form.origin_city,
      dest_city: form.dest_city,
      origin_node_id: form.origin_node_id,
      dest_node_id: form.dest_node_id,
      desired_price: form.desired_price,
      desired_time_h: form.desired_time_h,
      route_ref: form.route_ref,
    })
    ElMessage.success('询价单发布成功')
    router.push('/inquiries')
  } catch { /* ignore */ }
  finally { submitting.value = false }
}
</script>

<style scoped lang="scss">
.inquiry-form-page { max-width: 800px; margin: 0 auto; }
</style>
