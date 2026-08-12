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

  // 主布局 (含侧边栏)
  {
    path: '/',
    component: () => import('@/views/Layout.vue'),
    redirect: '/dashboard',
    children: [
      // 首页
      { path: '/dashboard', name: 'Dashboard', component: () => import('@/views/Dashboard.vue'), meta: { title: '首页看板', requiresAuth: true } },

      // 大宗换装优化
      { path: '/bulk/orders', name: 'BulkOrders', component: () => import('@/views/bulk/BulkOrderPage.vue'), meta: { title: '大宗订单', requiresAuth: true } },
      { path: '/bulk/optimization', name: 'BulkOptimization', component: () => import('@/views/bulk/BulkOptimizationPage.vue'), meta: { title: '换装优化', requiresAuth: true } },
      { path: '/bulk/results', name: 'BulkResults', component: () => import('@/views/bulk/BulkResultsPage.vue'), meta: { title: '优化结果', requiresAuth: true } },

      // 有色路径优化
      { path: '/nf/orders', name: 'NFOrders', component: () => import('@/views/nf/NFOrderPage.vue'), meta: { title: '有色订单', requiresAuth: true } },
      { path: '/nf/optimization', name: 'NFOptimization', component: () => import('@/views/nf/NFOptimizationPage.vue'), meta: { title: '路径优化', requiresAuth: true } },
      { path: '/nf/results', name: 'NFResults', component: () => import('@/views/nf/NFResultsPage.vue'), meta: { title: '优化结果', requiresAuth: true } },

      // 旧路由 (向后兼容，保留)
      { path: '/orders', name: 'Orders', component: () => import('@/views/OrderManager.vue'), meta: { title: '订单管理', requiresAuth: true } },
      { path: '/optimization', name: 'Optimization', component: () => import('@/views/optimization/OptimizationPage.vue'), meta: { title: '智能优化', requiresAuth: true } },
      { path: '/decision', name: 'Decision', component: () => import('@/views/decision/DecisionPage.vue'), meta: { title: '方案决策', requiresAuth: true } },

      // 公共功能
      { path: '/nodes', name: 'Nodes', component: () => import('@/views/monitoring/MonitoringPage.vue'), meta: { title: '节点监控', requiresAuth: true } },
      { path: '/emission', name: 'Emission', component: () => import('@/views/emission/EmissionPage.vue'), meta: { title: '环保追踪', requiresAuth: true } },
      { path: '/waybills', name: 'Waybills', component: () => import('@/views/waybill/WaybillPage.vue'), meta: { title: '电子运单', requiresAuth: true } },
      { path: '/scheduling', name: 'Scheduling', component: () => import('@/views/scheduling/SchedulingPage.vue'), meta: { title: '协同调度', requiresAuth: true } },
      { path: '/visualization', name: 'Visualization', component: () => import('@/views/visualization/VisualizationPage.vue'), meta: { title: '路径可视化', requiresAuth: true } },
      { path: '/settings', name: 'Settings', component: () => import('@/views/admin/AdminPage.vue'), meta: { title: '系统设置', requiresAuth: true } },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 导航守卫：未登录重定向到 /login
router.beforeEach((to, from, next) => {
  const authStore = useAuthStore()
  const publicPages = ['/login', '/register']

  if (!authStore.isAuthenticated && !publicPages.includes(to.path)) {
    next('/login')
  } else if (authStore.isAuthenticated && publicPages.includes(to.path)) {
    next('/dashboard')
  } else {
    next()
  }
})

export default router
