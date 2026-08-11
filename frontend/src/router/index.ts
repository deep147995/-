import { createRouter, createWebHistory, RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    component: () => import('@/views/Layout.vue'),
    redirect: '/dashboard',
    children: [
      { path: '/dashboard', name: 'Dashboard', component: () => import('@/views/Dashboard.vue'), meta: { title: '首页看板' } },
      { path: '/orders', name: 'Orders', component: () => import('@/views/OrderManager.vue'), meta: { title: '订单管理' } },
      { path: '/optimization', name: 'Optimization', component: () => import('@/views/optimization/OptimizationPage.vue'), meta: { title: '智能优化中心' } },
      { path: '/nodes', name: 'Nodes', component: () => import('@/views/monitoring/MonitoringPage.vue'), meta: { title: '节点监控' } },
      { path: '/decision', name: 'Decision', component: () => import('@/views/decision/DecisionPage.vue'), meta: { title: '方案决策' } },
      { path: '/emission', name: 'Emission', component: () => import('@/views/emission/EmissionPage.vue'), meta: { title: '环保追踪' } },
      { path: '/waybills', name: 'Waybills', component: () => import('@/views/waybill/WaybillPage.vue'), meta: { title: '电子运单' } },
      { path: '/scheduling', name: 'Scheduling', component: () => import('@/views/scheduling/SchedulingPage.vue'), meta: { title: '协同调度' } },
      { path: '/visualization', name: 'Visualization', component: () => import('@/views/visualization/VisualizationPage.vue'), meta: { title: '路径可视化' } },
      { path: '/settings', name: 'Settings', component: () => import('@/views/admin/AdminPage.vue'), meta: { title: '系统设置' } },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
