<template>
  <div class="home-page">
    <!-- 搜索区域 -->
    <section class="hero-section">
      <div class="hero-content">
        <h1 class="hero-title">多式联运路径智能查询</h1>
        <p class="hero-subtitle">覆盖湖南省16个关键节点，公路·铁路·水路一站式比价查询</p>
        <div class="search-box">
          <el-form :model="searchForm" inline size="large" @submit.prevent="handleSearch">
            <el-form-item label="起点">
              <el-autocomplete
                v-model="searchForm.origin_city"
                :fetch-suggestions="searchCities"
                placeholder="输入城市名，如：郴州市"
                style="width: 180px"
                clearable
              />
            </el-form-item>
            <el-icon :size="20" class="arrow-icon"><Right /></el-icon>
            <el-form-item label="终点">
              <el-autocomplete
                v-model="searchForm.dest_city"
                :fetch-suggestions="searchCities"
                placeholder="输入城市名，如：上海市"
                style="width: 180px"
                clearable
              />
            </el-form-item>
            <el-form-item label="品类">
              <el-select v-model="searchForm.cargo_type" style="width: 140px">
                <el-option label="普通大宗" value="general" />
                <el-option label="有色金属" value="nonferrous" />
                <el-option label="大型机械" value="machinery" />
                <el-option label="精密件" value="precision" />
              </el-select>
            </el-form-item>
            <el-form-item label="重量">
              <el-input-number v-model="searchForm.weight_ton" :min="1" :max="100000" style="width: 130px" />
              <span style="margin-left:4px;color:var(--color-text-secondary)">吨</span>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :icon="Search" @click="handleSearch" :loading="searching">
                查询路径
              </el-button>
            </el-form-item>
          </el-form>
        </div>
      </div>
    </section>

    <!-- 统计区 -->
    <section class="stats-section">
      <el-row :gutter="16">
        <el-col :span="6" v-for="stat in stats" :key="stat.label">
          <div class="kpi-card">
            <div class="kpi-value">{{ stat.value }}</div>
            <div class="kpi-label">{{ stat.label }}</div>
          </div>
        </el-col>
      </el-row>
    </section>

    <!-- 热门线路 -->
    <section class="card-panel">
      <h3 class="card-title">推荐线路模板</h3>
      <el-row :gutter="16">
        <el-col :span="8" v-for="route in popularRoutes" :key="route.label">
          <el-card shadow="hover" class="route-card" @click="quickSearch(route)">
            <div class="route-card-header">
              <span class="route-name">{{ route.label }}</span>
              <div class="mode-icons">
                <span v-for="m in route.modes" :key="m" class="mode-tag">{{ m }}</span>
              </div>
            </div>
            <div class="route-stats">
              <span>{{ route.cost }}</span>
              <span>{{ route.time }}</span>
              <span>{{ route.transship }}</span>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Search } from '@element-plus/icons-vue'
import { refApi, dashApi } from '@/api'
import type { CityOption, PlatformStats } from '@/types'

const router = useRouter()
const searching = ref(false)

const searchForm = reactive({
  origin_city: '郴州市',
  dest_city: '上海市',
  cargo_type: 'general',
  weight_ton: 100,
})

const cities = ref<CityOption[]>([])
const stats = ref([
  { label: '覆盖节点', value: '22' },
  { label: '运输方式', value: '3' },
  { label: '预置线路', value: '8' },
  { label: '活跃弧段', value: '76' },
])

const popularRoutes = [
  { label: '郴州 → 上海（铁水联运）', origin_city: '郴州市', dest_city: '上海市', modes: ['🚆', '🚢'], cost: '¥185/吨', time: '72h', transship: '1次换装' },
  { label: '怀化 → 上海（铁铁水联运）', origin_city: '怀化市', dest_city: '上海市', modes: ['🚆', '🚢'], cost: '¥240/吨', time: '82h', transship: '1次换装' },
  { label: '常德 → 上海（水运直达）', origin_city: '常德市', dest_city: '上海市', modes: ['🚢'], cost: '¥130/吨', time: '60h', transship: '1次换装' },
  { label: '岳阳 → 武汉（水运直达）', origin_city: '岳阳市', dest_city: '武汉市', modes: ['🚢'], cost: '¥60/吨', time: '12h', transship: '直达' },
  { label: '长沙 → 南京（铁路直达）', origin_city: '长沙市', dest_city: '南京市', modes: ['🚆'], cost: '¥130/吨', time: '16h', transship: '直达' },
  { label: '永州 → 上海（铁水联运）', origin_city: '永州市', dest_city: '上海市', modes: ['🚆', '🚢'], cost: '¥200/吨', time: '88h', transship: '1次换装' },
]

onMounted(async () => {
  try {
    const [cityData, statData] = await Promise.all([refApi.cities(), dashApi.statistics()])
    cities.value = cityData as any
    const s = statData as any
    if (s) {
      stats.value = [
        { label: '覆盖节点', value: String(s.active_nodes || 16) },
        { label: '活跃弧段', value: String(s.active_arcs || 53) },
        { label: '询价单', value: String(s.total_inquiries || 0) },
        { label: '运输中', value: String(s.in_transit_shipments || 0) },
      ]
    }
  } catch { /* ignore */ }
})

function searchCities(query: string, cb: Function) {
  const results = cities.value
    .filter(c => c.city.includes(query))
    .map(c => ({ value: c.city }))
  cb(results)
}

function handleSearch() {
  searching.value = true
  router.push({
    path: '/routes/results',
    query: {
      origin_city: searchForm.origin_city,
      dest_city: searchForm.dest_city,
      cargo_type: searchForm.cargo_type,
      weight_ton: String(searchForm.weight_ton),
    },
  })
  setTimeout(() => { searching.value = false }, 300)
}

function quickSearch(route: { origin_city: string; dest_city: string }) {
  searchForm.origin_city = route.origin_city
  searchForm.dest_city = route.dest_city
  handleSearch()
}
</script>

<style scoped lang="scss">
.home-page {
  max-width: 1200px;
  margin: 0 auto;
}

.hero-section {
  background: linear-gradient(135deg, #1A73E8 0%, #4791F0 50%, #74AEF8 100%);
  border-radius: 16px;
  padding: 48px 32px;
  margin-bottom: 24px;
  color: #FFFFFF;
  text-align: center;

  .hero-title {
    font-size: 32px;
    font-weight: 700;
    margin-bottom: 8px;
  }
  .hero-subtitle {
    font-size: 15px;
    opacity: 0.9;
    margin-bottom: 32px;
  }
}

.search-box {
  background: #FFFFFF;
  border-radius: 12px;
  padding: 24px 32px;
  display: inline-block;
  box-shadow: 0 4px 20px rgba(0,0,0,0.1);

  .arrow-icon {
    margin: 0 8px;
    color: var(--color-primary);
    vertical-align: middle;
  }

  :deep(.el-form-item) {
    margin-bottom: 0;
    margin-right: 12px;
  }
  :deep(.el-form-item__label) {
    color: var(--color-text-secondary);
    font-weight: 500;
  }
}

.stats-section {
  margin-bottom: 24px;
}

.route-card {
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
  border-radius: 10px;
  margin-bottom: 12px;

  &:hover {
    transform: translateY(-2px);
  }

  .route-card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
    .route-name { font-weight: 600; font-size: 14px; }
    .mode-tag {
      background: var(--color-primary-light);
      color: var(--color-primary);
      padding: 2px 8px;
      border-radius: 4px;
      font-size: 12px;
      margin-left: 4px;
    }
  }
  .route-stats {
    display: flex;
    gap: 16px;
    font-size: 13px;
    color: var(--color-text-secondary);
  }
}
</style>
