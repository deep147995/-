import { createRouter, createWebHistory, RouteRecordRaw } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const routes: RouteRecordRaw[] = [
  // 登录/注册 (无侧边栏)
  {
    path: '/login',
    component: () => import('@/views/auth/AuthLayout.vue'),
    children: [
      { path: '', name: 'Login', component: () => import('@/views/auth/LoginPage.vue'), meta: { title: '登录' } },
    ],
  },
  {
    path: '/register',
    component: () => import('@/views/auth/AuthLayout.vue'),
    children: [
      { path: '', name: 'Register', component: () => import('@/views/auth/RegisterPage.vue'), meta: { title: '注册' } },
    ],
  },

  // 公开追踪页 (无侧边栏)
  {
    path: '/tracking',
    name: 'PublicTracking',
    component: () => import('@/views/shipment/TrackingPage.vue'),
    meta: { title: '订单追踪' },
  },

  // 主布局 (含侧边栏)
  {
    path: '/',
    component: () => import('@/views/Layout.vue'),
    redirect: '/home',
    children: [
      // 首页
      { path: '/home', name: 'Home', component: () => import('@/views/HomePage.vue'), meta: { title: '首页', requiresAuth: true } },

      // 路径查询
      { path: '/routes/results', name: 'RouteResults', component: () => import('@/views/routes/RouteResultsPage.vue'), meta: { title: '路径查询结果', requiresAuth: true } },
      { path: '/routes/detail', name: 'RouteDetail', component: () => import('@/views/routes/RouteDetailPage.vue'), meta: { title: '路径详情', requiresAuth: true } },

      // 询价管理（托运人）
      { path: '/inquiries', name: 'InquiryList', component: () => import('@/views/inquiry/InquiryListPage.vue'), meta: { title: '我的询价', requiresAuth: true } },
      { path: '/inquiries/create', name: 'InquiryCreate', component: () => import('@/views/inquiry/InquiryFormPage.vue'), meta: { title: '发布询价', requiresAuth: true } },
      { path: '/inquiries/:id', name: 'InquiryDetail', component: () => import('@/views/inquiry/InquiryDetailPage.vue'), meta: { title: '询价详情', requiresAuth: true } },

      // 报价大厅（承运人）
      { path: '/quote-hall', name: 'QuoteHall', component: () => import('@/views/inquiry/QuoteHallPage.vue'), meta: { title: '询价大厅', requiresAuth: true } },
      { path: '/quotes', name: 'MyQuotes', component: () => import('@/views/inquiry/MyQuotesPage.vue'), meta: { title: '我的报价', requiresAuth: true } },

      // 运输订单
      { path: '/shipments', name: 'ShipmentList', component: () => import('@/views/shipment/ShipmentListPage.vue'), meta: { title: '运输订单', requiresAuth: true } },
      { path: '/shipments/:id', name: 'ShipmentDetail', component: () => import('@/views/shipment/ShipmentDetailPage.vue'), meta: { title: '订单详情', requiresAuth: true } },

      // 数据分析中心
      { path: '/analytics', name: 'AnalyticsPage', component: () => import('@/views/analytics/AnalyticsPage.vue'), meta: { title: '数据分析', requiresAuth: true } },

      // 支付结算
      { path: '/payments', name: 'PaymentPage', component: () => import('@/views/payment/PaymentPage.vue'), meta: { title: '支付结算', requiresAuth: true } },

      // 需求预测
      { path: '/predictions', name: 'PredictionPage', component: () => import('@/views/prediction/PredictionPage.vue'), meta: { title: '需求预测', requiresAuth: true } },

      // 报告导出
      { path: '/reports', name: 'ReportPage', component: () => import('@/views/report/ReportPage.vue'), meta: { title: '报告导出', requiresAuth: true } },

      // 订单审核
      { path: '/approvals', name: 'ApprovalList', component: () => import('@/views/approval/ApprovalListPage.vue'), meta: { title: '订单审核', requiresAuth: true } },
      { path: '/approvals/:id', name: 'ApprovalDetail', component: () => import('@/views/approval/ApprovalDetailPage.vue'), meta: { title: '审核详情', requiresAuth: true } },

      // 知识库
      { path: '/nodes-ref', name: 'NodeReference', component: () => import('@/views/knowledge/NodeReferencePage.vue'), meta: { title: '节点速查', requiresAuth: true } },
      { path: '/rates', name: 'RateStandards', component: () => import('@/views/knowledge/RateStandardPage.vue'), meta: { title: '费率标准', requiresAuth: true } },
      { path: '/policy', name: 'PolicyInfo', component: () => import('@/views/knowledge/PolicyPage.vue'), meta: { title: '政策信息', requiresAuth: true } },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 导航守卫
router.beforeEach((to, from, next) => {
  const authStore = useAuthStore()
  const publicPages = ['/login', '/register', '/tracking']

  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    next('/login')
  } else if (authStore.isAuthenticated && publicPages.includes(to.path)) {
    next('/home')
  } else {
    next()
  }
})

export default router
