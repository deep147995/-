/** API模块统一导出 */
import client from './client'
export { client }

// 认证
export const authApi = {
  login: (data: any) => client.post('/auth/login', data),
  register: (data: any) => client.post('/auth/register', data),
  me: () => client.get('/auth/me'),
}

// 订单
export const orderApi = {
  list: (params?: any) => client.get('/orders', { params }),
  create: (data: any) => client.post('/orders', data),
  get: (id: number) => client.get(`/orders/${id}`),
  update: (id: number, data: any) => client.put(`/orders/${id}`, data),
  delete: (id: number) => client.delete(`/orders/${id}`),
  pool: () => client.get('/orders/pool'),
}

// 优化
export const optimApi = {
  single: (data: any) => client.post('/optimization/single', data),
  compare: (data: any) => client.post('/optimization/compare', data),
  joint: (data: any) => client.post('/optimization/joint', data),
  taskStatus: (taskId: string) => client.get(`/optimization/tasks/${taskId}`),
  results: (orderId: number) => client.get(`/optimization/results/${orderId}`),
  convergence: (resultId: number) => client.get(`/optimization/convergence/${resultId}`),
  pareto: (orderId: number) => client.get(`/optimization/pareto/${orderId}`),
}

// 敏感性分析
export const sensitivityApi = {
  analyze: (data: any) => client.post('/sensitivity/analyze', data),
  history: (orderId: number) => client.get(`/sensitivity/history/${orderId}`),
}

// 节点监控
export const nodeApi = {
  list: (params?: any) => client.get('/nodes', { params }),
  detail: (id: number) => client.get(`/nodes/${id}`),
  bottlenecks: () => client.get('/nodes/bottlenecks'),
  alternatives: (id: number) => client.get(`/nodes/${id}/alternatives`),
  updateQueue: (id: number, queueH: number) => client.post(`/nodes/${id}/queue`, null, { params: { queue_h: queueH } }),
}

// 运单
export const waybillApi = {
  list: (params?: any) => client.get('/waybills', { params }),
  generate: (data: any) => client.post('/waybills/generate', data),
  get: (id: number) => client.get(`/waybills/${id}`),
  updateStatus: (id: number, status: string) => client.put(`/waybills/${id}/status`, null, { params: { status } }),
  verify: (id: number) => client.get(`/waybills/${id}/verify`),
}

// 环保
export const envApi = {
  carbon: (resultId: number) => client.get(`/environment/carbon/${resultId}`),
  cbam: (resultId: number) => client.get(`/environment/cbam/${resultId}`),
  factors: () => client.get('/environment/factors'),
}

// 看板
export const dashApi = {
  capacity: () => client.get('/dashboard/capacity'),
  statistics: () => client.get('/dashboard/statistics'),
}

// 参考数据
export const refApi = {
  nodes: () => client.get('/reference/nodes'),
  cargoTypes: () => client.get('/reference/cargo-types'),
  modes: () => client.get('/reference/transport-modes'),
}

// 管理
export const adminApi = {
  listNodes: () => client.get('/admin/nodes'),
  createNode: (data: any) => client.post('/admin/nodes', data),
  updateNode: (id: number, data: any) => client.put(`/admin/nodes/${id}`, data),
  deleteNode: (id: number) => client.delete(`/admin/nodes/${id}`),
  listArcs: () => client.get('/admin/arcs'),
  createArc: (data: any) => client.post('/admin/arcs', data),
  cargoCategories: () => client.get('/admin/cargo-categories'),
}

// 有色路径优化 (NF)
export const nfOrderApi = {
  list: (params?: any) => client.get('/nf/orders', { params }),
  create: (data: any) => client.post('/nf/orders', data),
  get: (id: number) => client.get(`/nf/orders/${id}`),
  update: (id: number, data: any) => client.put(`/nf/orders/${id}`, data),
  delete: (id: number) => client.delete(`/nf/orders/${id}`),
  pool: () => client.get('/nf/orders/pool'),
}

export const nfOptimApi = {
  single: (data: any) => client.post('/nf/optimization/single', data),
  compare: (data: any) => client.post('/nf/optimization/compare', data),
  joint: (data: any) => client.post('/nf/optimization/joint', data),
  taskStatus: (taskId: string) => client.get(`/nf/optimization/tasks/${taskId}`),
  results: (orderId: number) => client.get(`/nf/optimization/results/${orderId}`),
  convergence: (resultId: number) => client.get(`/nf/optimization/convergence/${resultId}`),
  pareto: (orderId: number) => client.get(`/nf/optimization/pareto/${orderId}`),
}

// 大宗换装优化 (Bulk)
export const bulkOrderApi = {
  list: (params?: any) => client.get('/bulk/orders', { params }),
  create: (data: any) => client.post('/bulk/orders', data),
  get: (id: number) => client.get(`/bulk/orders/${id}`),
  update: (id: number, data: any) => client.put(`/bulk/orders/${id}`, data),
  delete: (id: number) => client.delete(`/bulk/orders/${id}`),
  pool: () => client.get('/bulk/orders/pool'),
}

export const bulkOptimApi = {
  single: (data: any) => client.post('/bulk/optimization/single', data),
  compare: (data: any) => client.post('/bulk/optimization/compare', data),
  taskStatus: (taskId: string) => client.get(`/bulk/optimization/tasks/${taskId}`),
  results: (orderId: number) => client.get(`/bulk/optimization/results/${orderId}`),
  convergence: (resultId: number) => client.get(`/bulk/optimization/convergence/${resultId}`),
}
