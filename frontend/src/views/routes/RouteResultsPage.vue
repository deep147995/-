<template>
  <div class="route-results-page">
    <!-- 搜索栏 -->
    <div class="card-panel search-bar">
      <el-form :model="searchForm" inline size="large" @submit.prevent="doSearch">
        <el-form-item label="起点">
          <el-autocomplete v-model="searchForm.origin_city" :fetch-suggestions="searchCities" placeholder="城市名" style="width:160px" />
        </el-form-item>
        <el-icon :size="20"><Right /></el-icon>
        <el-form-item label="终点">
          <el-autocomplete v-model="searchForm.dest_city" :fetch-suggestions="searchCities" placeholder="城市名" style="width:160px" />
        </el-form-item>
        <el-form-item label="品类">
          <el-select v-model="searchForm.cargo_type" style="width:120px">
            <el-option label="普通大宗" value="general" />
            <el-option label="有色金属" value="nonferrous" />
            <el-option label="大型机械" value="machinery" />
          </el-select>
        </el-form-item>
        <el-form-item label="重量">
          <el-input-number v-model="searchForm.weight_ton" :min="1" style="width:120px" />
          <span style="margin-left:4px;color:var(--color-text-secondary)">吨</span>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="doSearch" :loading="loading">搜索</el-button>
        </el-form-item>
      </el-form>
    </div>

    <!-- 排序 -->
    <div class="sort-bar" v-if="routes.length > 0">
      <span class="result-count">共 {{ routes.length }} 条方案</span>
      <el-radio-group v-model="sortBy" size="small" @change="applySort">
        <el-radio-button value="default">综合排序</el-radio-button>
        <el-radio-button value="cost">最低费用</el-radio-button>
        <el-radio-button value="time">最短时间</el-radio-button>
        <el-radio-button value="transship">最少换装</el-radio-button>
      </el-radio-group>
    </div>

    <!-- Loading -->
    <div v-if="loading" class="loading-area">
      <el-skeleton :rows="3" animated />
    </div>

    <!-- 空状态 -->
    <el-empty v-if="!loading && routes.length === 0 && searched" description="未找到匹配的路径方案，请尝试调整起终点城市" />

    <!-- 路径卡片列表 -->
    <div class="route-cards" v-if="!loading && routes.length > 0">
      <el-card
        v-for="route in sortedRoutes"
        :key="route.id"
        shadow="hover"
        class="route-card-item"
        @click="goDetail(route)"
      >
        <div class="card-top">
          <div class="route-modes">
            <template v-for="(m, i) in route.mode_icons" :key="i">
              <span class="mode-badge">{{ m }} {{ route.mode_labels[i] }}</span>
              <el-icon v-if="i < route.mode_labels.length - 1" class="arrow"><Right /></el-icon>
            </template>
          </div>
          <div class="route-labels">
            <el-tag v-for="lb in route.labels" :key="lb" size="small" effect="dark" round
                    :type="lb.includes('经济') ? 'success' : lb.includes('快') ? 'warning' : 'info'">
              {{ lb }}
            </el-tag>
          </div>
        </div>

        <div class="card-path">
          <template v-for="(name, i) in route.path_names" :key="i">
            <span class="path-node">{{ name }}</span>
            <el-icon v-if="i < route.path_names.length - 1" class="path-arrow"><Right /></el-icon>
          </template>
        </div>

        <el-divider style="margin: 12px 0" />

        <el-row :gutter="16">
          <el-col :span="6">
            <div class="metric">
              <span class="metric-label">费用</span>
              <span class="metric-value">¥{{ route.total_cost_per_ton }}/吨</span>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="metric">
              <span class="metric-label">总耗时</span>
              <span class="metric-value">{{ route.total_time_h }}h</span>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="metric">
              <span class="metric-label">总距离</span>
              <span class="metric-value">{{ route.total_distance_km }}km</span>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="metric">
              <span class="metric-label">碳排放</span>
              <span class="metric-value">{{ route.total_carbon_kg }}kg</span>
            </div>
          </el-col>
        </el-row>
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { routeApi, refApi } from '@/api'
import type { RouteResult, CityOption } from '@/types'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const searched = ref(false)
const routes = ref<RouteResult[]>([])
const cities = ref<CityOption[]>([])
const sortBy = ref('default')

const searchForm = reactive({
  origin_city: (route.query.origin_city as string) || '郴州市',
  dest_city: (route.query.dest_city as string) || '上海市',
  cargo_type: (route.query.cargo_type as string) || 'general',
  weight_ton: Number(route.query.weight_ton) || 100,
})

const sortedRoutes = computed(() => {
  const arr = [...routes.value]
  if (sortBy.value === 'cost') arr.sort((a, b) => a.total_cost_per_ton - b.total_cost_per_ton)
  else if (sortBy.value === 'time') arr.sort((a, b) => a.total_time_h - b.total_time_h)
  else if (sortBy.value === 'transship') arr.sort((a, b) => a.transship_count - b.transship_count)
  return arr
})

onMounted(async () => {
  try {
    cities.value = await refApi.cities() as any
  } catch { /* ignore */ }
  if (route.query.origin_city) {
    doSearch()
  }
})

function searchCities(query: string, cb: Function) {
  cb(cities.value.filter(c => c.city.includes(query)).map(c => ({ value: c.city })))
}

async function doSearch() {
  loading.value = true
  searched.value = true
  try {
    const res = await routeApi.search({
      origin_city: searchForm.origin_city,
      dest_city: searchForm.dest_city,
      cargo_type: searchForm.cargo_type,
      weight_ton: searchForm.weight_ton,
    })
    routes.value = res as any
  } catch { /* ignore */ }
  finally { loading.value = false }
}

function applySort() {}

function goDetail(rt: RouteResult) {
  router.push({
    path: '/routes/detail',
    query: {
      route_id: rt.id,
      origin_city: searchForm.origin_city,
      dest_city: searchForm.dest_city,
      cargo_type: searchForm.cargo_type,
      weight_ton: String(searchForm.weight_ton),
    },
  })
}
</script>

<style scoped lang="scss">
.route-results-page { max-width: 1200px; margin: 0 auto; }

.search-bar {
  padding: 20px 24px;
  :deep(.el-form-item) { margin-bottom: 0; }
}

.sort-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin: 16px 0;
  .result-count { font-size: 14px; color: var(--color-text-secondary); }
}

.route-card-item {
  margin-bottom: 12px;
  border-radius: 10px;
  cursor: pointer;
  transition: transform 0.15s, box-shadow 0.15s;
  &:hover { transform: translateY(-2px); }

  .card-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
  }

  .route-modes {
    display: flex;
    align-items: center;
    gap: 4px;
    .mode-badge {
      background: var(--color-primary-light);
      color: var(--color-primary);
      padding: 2px 10px;
      border-radius: 12px;
      font-size: 13px;
    }
    .arrow { color: var(--color-text-muted); }
  }

  .card-path {
    display: flex;
    align-items: center;
    gap: 4px;
    flex-wrap: wrap;
    .path-node {
      font-size: 13px;
      color: var(--color-text-secondary);
    }
    .path-arrow { color: var(--color-text-muted); font-size: 12px; }
  }

  .metric {
    text-align: center;
    .metric-label { display: block; font-size: 12px; color: var(--color-text-muted); margin-bottom: 2px; }
    .metric-value { font-size: 16px; font-weight: 600; color: var(--color-text); }
  }
}

.loading-area { padding: 24px; }
</style>
