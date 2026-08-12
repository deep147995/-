<template>
  <div class="policy-page">
    <h2>政策信息</h2>
    <p style="color:var(--color-text-secondary);margin-bottom:24px;">国家及湖南省多式联运相关扶持政策概要</p>

    <el-row :gutter="16">
      <el-col :span="12" v-for="(p, idx) in policies" :key="idx" style="margin-bottom:16px;">
        <el-card shadow="hover" class="policy-card">
          <div class="policy-header">
            <el-tag :type="p.tagType" size="small">{{ p.tag }}</el-tag>
            <span class="policy-date">{{ p.date }}</span>
          </div>
          <h3>{{ p.title }}</h3>
          <p class="policy-summary">{{ p.summary }}</p>
          <ul class="policy-points">
            <li v-for="(pt, i) in p.points" :key="i">{{ pt }}</li>
          </ul>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
const policies = [
  {
    tag: '国家政策', tagType: 'danger', date: '2024年',
    title: '《推进多式联运发展优化调整运输结构工作方案》',
    summary: '国务院办公厅印发，明确到2025年多式联运发展水平明显提升，集装箱铁水联运量年均增长15%以上。',
    points: [
      '重点推进"公转铁""公转水"，提高铁路、水路货运比例',
      '对铁水联运、公铁联运给予运价下浮和补贴支持',
      '建设一批多式联运示范工程，完善换装设施标准',
    ],
  },
  {
    tag: '湖南省', tagType: 'success', date: '2023年',
    title: '《湖南省推进多式联运发展优化调整运输结构工作方案》',
    summary: '湖南省交通运输厅发布，结合省内湘江-长江黄金水道和铁路网优势，重点推进五大联运通道建设。',
    points: [
      '重点建设"长沙-岳阳-武汉-上海"湘江铁水联运通道',
      '对集装箱铁水联运给予100-300元/TEU补贴',
      '支持岳阳城陵矶港、长沙霞凝港等核心枢纽扩能升级',
    ],
  },
  {
    tag: '国家政策', tagType: 'danger', date: '2024年',
    title: '《交通强国建设纲要》多式联运专项',
    summary: '交通运输部发布，提出构建"全国123出行交通圈"和"全球123快货物流圈"。',
    points: [
      '到2035年基本建成交通强国，多式联运成为主导运输组织方式',
      '推广"一单制"多式联运服务，实现全程无缝衔接',
      '加强多式联运信息平台建设，推动数据互联互通',
    ],
  },
  {
    tag: '碳减排', tagType: 'warning', date: '2023年',
    title: '《绿色交通"十四五"发展规划》',
    summary: '交通运输领域碳达峰实施方案，鼓励低碳运输方式替代高碳排放公路运输。',
    points: [
      '铁路运输碳排放仅为公路的1/3，水路运输仅为公路的1/8',
      '对采用铁水联运方式的企业，在碳交易市场中给予配额优惠',
      '推广新能源车辆在短途接驳中的应用',
    ],
  },
]
</script>

<style scoped lang="scss">
.policy-page { max-width: 1200px; margin: 0 auto; }
h2 { font-size: 20px; font-weight: 600; }

.policy-card {
  border-radius: 12px;
  height: 100%;
  .policy-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
    .policy-date { font-size: 12px; color: var(--color-text-muted); }
  }
  h3 { font-size: 15px; font-weight: 600; margin-bottom: 8px; line-height: 1.5; }
  .policy-summary {
    font-size: 13px;
    color: var(--color-text-secondary);
    margin-bottom: 12px;
    line-height: 1.6;
  }
  .policy-points {
    padding-left: 16px;
    font-size: 13px;
    color: var(--color-text-secondary);
    li { margin-bottom: 4px; }
  }
}
</style>
