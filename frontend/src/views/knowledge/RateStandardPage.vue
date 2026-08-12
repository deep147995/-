<template>
  <div class="rate-page">
    <h2>费率标准参考</h2>
    <p style="color:var(--color-text-secondary);margin-bottom:24px;">湖南省多式联运各运输方式基准费率（参考值，实际以承运人报价为准）</p>

    <el-row :gutter="16">
      <el-col :span="8" v-for="mode in modes" :key="mode.code">
        <el-card shadow="hover" class="mode-card">
          <div class="mode-icon">{{ mode.icon }}</div>
          <h3>{{ mode.name }}</h3>
          <el-divider />
          <div class="rate-item" v-for="item in mode.items" :key="item.label">
            <span class="rate-label">{{ item.label }}</span>
            <span class="rate-value">{{ item.value }}</span>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <div class="card-panel" style="margin-top:24px;">
      <h3 class="card-title">换装费用参考</h3>
      <el-table :data="transshipRates" size="small">
        <el-table-column prop="combo" label="换装组合" width="150" />
        <el-table-column prop="desc" label="说明" min-width="300" />
        <el-table-column prop="cost_range" label="费用范围" width="150" />
        <el-table-column prop="time_range" label="时间范围" width="150" />
        <el-table-column prop="typical_nodes" label="典型换装节点" min-width="250" />
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
const modes = [
  {
    code: 'road', icon: '🚛', name: '公路运输',
    items: [
      { label: '基准运价', value: '¥0.85/吨·公里' },
      { label: '平均速度', value: '60 km/h' },
      { label: '碳排放因子', value: '0.062 kg/吨·公里' },
      { label: '货损率', value: '1.5‰' },
      { label: '可靠性', value: '92%' },
      { label: '适用场景', value: '短途接驳、末端配送' },
    ],
  },
  {
    code: 'rail', icon: '🚆', name: '铁路运输',
    items: [
      { label: '基准运价', value: '¥0.38/吨·公里' },
      { label: '平均速度', value: '75 km/h' },
      { label: '碳排放因子', value: '0.022 kg/吨·公里' },
      { label: '货损率', value: '0.5‰' },
      { label: '可靠性', value: '97%' },
      { label: '适用场景', value: '中长途干线运输' },
    ],
  },
  {
    code: 'waterway', icon: '🚢', name: '水路运输',
    items: [
      { label: '基准运价', value: '¥0.15/吨·公里' },
      { label: '平均速度', value: '20 km/h' },
      { label: '碳排放因子', value: '0.008 kg/吨·公里' },
      { label: '货损率', value: '0.2‰' },
      { label: '可靠性', value: '90%' },
      { label: '适用场景', value: '大宗物资长途运输' },
    ],
  },
]

const transshipRates = [
  { combo: '公 ↔ 铁', desc: '公路与铁路之间的换装，通常发生在铁路货场', cost_range: '¥120-280/次', time_range: '2-4h', typical_nodes: '株洲北站、长沙北站、湘潭九华物流园' },
  { combo: '公 ↔ 水', desc: '公路与水路之间的换装，通常发生在港口码头', cost_range: '¥150-300/次', time_range: '3-5h', typical_nodes: '衡阳松木港、长沙霞凝港、岳阳城陵矶港' },
  { combo: '铁 ↔ 水', desc: '铁路与水路之间的换装，多式联运核心换装类型', cost_range: '¥200-400/次', time_range: '3.5-5h', typical_nodes: '长沙霞凝港、岳阳城陵矶港、武汉阳逻港' },
]
</script>

<style scoped lang="scss">
.rate-page { max-width: 1200px; margin: 0 auto; }
h2 { font-size: 20px; font-weight: 600; }

.mode-card {
  text-align: center;
  border-radius: 12px;
  .mode-icon { font-size: 48px; margin-bottom: 8px; }
  h3 { font-size: 18px; color: var(--color-primary); margin-bottom: 0; }
  .rate-item {
    display: flex;
    justify-content: space-between;
    padding: 6px 0;
    font-size: 14px;
    .rate-label { color: var(--color-text-secondary); }
    .rate-value { font-weight: 600; color: var(--color-text); }
  }
}
</style>
