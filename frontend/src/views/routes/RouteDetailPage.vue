<template>
  <div class="route-detail-page" v-loading="loading">
    <div v-if="detail">
      <!-- 路径概览 -->
      <div class="card-panel">
        <el-page-header @back="$router.back()" :content="detail.route?.name || '路径详情'" />
        <div style="margin-top: 16px;">
          <div class="route-modes-header">
            <template v-for="(m, i) in detail.route.mode_icons" :key="i">
              <span class="mode-pill">{{ m }} {{ detail.route.mode_labels[i] }}</span>
              <el-icon v-if="i < detail.route.mode_labels.length - 1" color="var(--color-text-muted)"><Right /></el-icon>
            </template>
          </div>
          <div class="route-labels" style="margin-top: 8px;">
            <el-tag v-for="lb in detail.route.labels" :key="lb" effect="dark" round size="small"
                    :type="lb.includes('经济') ? 'success' : lb.includes('快') ? 'warning' : 'info'">
              {{ lb }}
            </el-tag>
          </div>
        </div>
      </div>

      <el-row :gutter="16">
        <el-col :span="16">
          <!-- 费用拆解 -->
          <div class="card-panel">
            <h3 class="card-title">费用与关键指标</h3>
            <el-row :gutter="12">
              <el-col :span="6" v-for="m in keyMetrics" :key="m.label">
                <div class="kpi-card" style="padding:16px;">
                  <div class="kpi-label">{{ m.label }}</div>
                  <div class="kpi-value" style="font-size:24px;">{{ m.value }}</div>
                </div>
              </el-col>
            </el-row>
            <el-table :data="detail.cost_breakdown_table" style="margin-top:16px;" size="small">
              <el-table-column prop="segment" label="区段" />
              <el-table-column prop="mode" label="运输方式" width="80" />
              <el-table-column prop="distance" label="距离" width="80" />
              <el-table-column prop="time" label="耗时" width="70" />
              <el-table-column prop="cost" label="费用" width="90" />
              <el-table-column prop="carbon" label="碳排放" width="80" />
            </el-table>
          </div>

          <!-- 时间线 -->
          <div class="card-panel">
            <h3 class="card-title">运输时间线</h3>
            <el-timeline>
              <el-timeline-item
                v-for="item in detail.timeline"
                :key="item.step"
                :timestamp="item.time"
                placement="top"
                :color="item.action === '到达目的地' ? '#0F9D58' : '#1A73E8'"
              >
                <strong>{{ item.node }}</strong>
                <el-tag size="small" style="margin-left:8px;">{{ item.action }}</el-tag>
                <span style="margin-left:6px;color:var(--color-text-secondary);">{{ item.mode }}</span>
              </el-timeline-item>
            </el-timeline>
          </div>
        </el-col>

        <el-col :span="8">
          <!-- 班期参考 -->
          <div class="card-panel">
            <h3 class="card-title">班期参考</h3>
            <ul class="schedule-list" v-if="detail.schedule_reference.length">
              <li v-for="s in detail.schedule_reference" :key="s">{{ s }}</li>
            </ul>
            <el-empty v-else description="暂无班期信息" :image-size="60" />
          </div>

          <!-- 操作 -->
          <div class="card-panel">
            <h3 class="card-title">快速操作</h3>
            <el-button type="primary" size="large" style="width:100%;margin-bottom:8px;" @click="goInquiry">
              发布询价
            </el-button>
            <el-button size="large" style="width:100%;" @click="$router.back()">
              返回列表
            </el-button>
          </div>
        </el-col>
      </el-row>
    </div>
    <el-empty v-if="!loading && !detail" description="路径详情加载失败" />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { routeApi } from '@/api'
import type { RouteDetail } from '@/types'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const detail = ref<RouteDetail | null>(null)

const keyMetrics = computed(() => {
  if (!detail.value) return []
  const r = detail.value.route
  return [
    { label: '总费用', value: `¥${r.total_cost_per_ton}/吨` },
    { label: '总时间', value: `${r.total_time_h}h` },
    { label: '总距离', value: `${r.total_distance_km}km` },
    { label: '换装次数', value: `${r.transship_count}次` },
  ]
})

onMounted(async () => {
  const route_id = route.query.route_id as string
  if (!route_id) return
  loading.value = true
  try {
    const res = await routeApi.detail({
      route_id,
      origin_city: (route.query.origin_city as string) || '',
      dest_city: (route.query.dest_city as string) || '',
      cargo_type: (route.query.cargo_type as string) || 'general',
      weight_ton: Number(route.query.weight_ton) || 100,
    })
    detail.value = res as any
  } catch { /* ignore */ }
  finally { loading.value = false }
})

function goInquiry() {
  if (!detail.value) return
  router.push({
    path: '/inquiries/create',
    query: {
      origin_city: detail.value.route.origin_city,
      dest_city: detail.value.route.dest_city,
      path_nodes: JSON.stringify(detail.value.route.path_nodes),
      mode_sequence: JSON.stringify(detail.value.route.mode_sequence),
      total_cost_per_ton: String(detail.value.route.total_cost_per_ton),
      total_time_h: String(detail.value.route.total_time_h),
    },
  })
}
</script>

<style scoped lang="scss">
.route-detail-page { max-width: 1200px; margin: 0 auto; }

.route-modes-header {
  display: flex;
  align-items: center;
  gap: 8px;
  .mode-pill {
    background: var(--color-primary-light);
    color: var(--color-primary);
    padding: 4px 14px;
    border-radius: 16px;
    font-size: 14px;
    font-weight: 600;
  }
}

.schedule-list {
  list-style: none;
  padding: 0;
  li {
    padding: 8px 0;
    border-bottom: 1px solid var(--color-border-light);
    font-size: 13px;
    color: var(--color-text-secondary);
    &:last-child { border-bottom: none; }
  }
}
</style>
