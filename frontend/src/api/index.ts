/** API 模块 — 多式联运路径智能查询平台 */
import client from './client'
export { client }

// ====== 认证 ======
export const authApi = {
  login: (data: { username: string; password: string }) => client.post('/auth/login', data),
  register: (data: any) => client.post('/auth/register', data),
  me: () => client.get('/auth/me'),
}

// ====== 路径查询 ======
export const routeApi = {
  search: (data: {
    origin_city: string; dest_city: string
    cargo_type?: string; weight_ton?: number; max_transship?: number
  }) => client.post('/routes/search', data),
  detail: (params: {
    route_id: string; origin_city?: string; dest_city?: string
    cargo_type?: string; weight_ton?: number
  }) => client.get('/routes/detail', { params }),
}

// ====== 询价报价 ======
export const inquiryApi = {
  create: (data: any) => client.post('/inquiries', data),
  list: (params?: { status?: string }) => client.get('/inquiries', { params }),
  detail: (id: number) => client.get(`/inquiries/${id}`),
  quote: (inquiryId: number, data: { price_per_ton: number; available_days?: number; note?: string }) =>
    client.post(`/inquiries/${inquiryId}/quote`, data),
  accept: (inquiryId: number, quoteId: number) =>
    client.post(`/inquiries/${inquiryId}/accept/${quoteId}`),
  cancelAccept: (inquiryId: number) =>
    client.post(`/inquiries/${inquiryId}/cancel-accept`),
}

export const quotationApi = {
  list: () => client.get('/quotations'),
}

// ====== 运输订单 & 追踪 ======
export const shipmentApi = {
  create: (data: any) => client.post('/shipments', data),
  list: (params?: { status?: string }) => client.get('/shipments', { params }),
  detail: (id: number) => client.get(`/shipments/${id}`),
  track: (shipmentNo: string) => client.get(`/shipments/track/${shipmentNo}`),
  pushEvent: (shipmentId: number, data: {
    node_name?: string; event_type: string; location?: string; note?: string
  }) => client.post(`/shipments/${shipmentId}/events`, data),
  events: (shipmentId: number) => client.get(`/shipments/${shipmentId}/events`),
}

// ====== 节点 ======
export const nodeApi = {
  list: (params?: any) => client.get('/nodes', { params }),
  detail: (id: number) => client.get(`/nodes/${id}`),
  bottlenecks: () => client.get('/nodes/bottlenecks'),
  alternatives: (id: number) => client.get(`/nodes/${id}/alternatives`),
}

// ====== 看板 ======
export const dashApi = {
  capacity: () => client.get('/dashboard/capacity'),
  statistics: () => client.get('/dashboard/statistics'),
}

// ====== 参考数据 ======
export const refApi = {
  cities: () => client.get('/reference/cities'),
  nodes: () => client.get('/reference/nodes'),
  cargoTypes: () => client.get('/reference/cargo-types'),
  modes: () => client.get('/reference/transport-modes'),
}

// ====== 管理 (保留) ======
export const adminApi = {
  listNodes: () => client.get('/admin/nodes'),
  createNode: (data: any) => client.post('/admin/nodes', data),
  updateNode: (id: number, data: any) => client.put(`/admin/nodes/${id}`, data),
  deleteNode: (id: number) => client.delete(`/admin/nodes/${id}`),
  listArcs: () => client.get('/admin/arcs'),
  createArc: (data: any) => client.post('/admin/arcs', data),
  cargoCategories: () => client.get('/admin/cargo-categories'),
}

// ====== 报告导出 ======
export const reportApi = {
  previewOrders: (params?: any) => client.get('/reports/preview', { params }),
  exportOrders: (params?: any) => client.get('/reports/orders', { params, responseType: 'blob' }),
  exportSummary: (params?: any) => client.get('/reports/summary', { params, responseType: 'blob' }),
}

// ====== 需求预测 ======
export const predictionApi = {
  demand: () => client.get('/predictions/demand'),
  trends: () => client.get('/predictions/trends'),
  refresh: () => client.post('/predictions/refresh'),
}

// ====== 数据分析 ======
export const analyticsApi = {
  overview: (params?: any) => client.get('/analytics/overview', { params }),
  carriers: (params?: any) => client.get('/analytics/carriers', { params }),
  routes: (params?: any) => client.get('/analytics/routes', { params }),
  trends: (params?: any) => client.get('/analytics/trends', { params }),
  optimization: (params?: any) => client.get('/analytics/optimization', { params }),
}

// ====== 支付结算 ======
export const paymentApi = {
  create: (data: { shipment_id: number; payment_method: string; payment_type: string; installment_count?: number; credit_days?: number }) =>
    client.post('/payments/create', data),
  list: (params?: { status?: string }) => client.get('/payments', { params }),
  detail: (id: number) => client.get(`/payments/${id}`),
  pay: (id: number, data: { installment_no?: number }) => client.post(`/payments/${id}/pay`, data),
  methods: () => client.get('/payments/methods'),
}

// ====== 审核流程 ======
export const approvalApi = {
  submit: (shipmentId: number) => client.post(`/approvals/submit/${shipmentId}`),
  list: (params?: { status?: string }) => client.get('/approvals', { params }),
  detail: (id: number) => client.get(`/approvals/${id}`),
  review: (id: number, data: { action: string; comment?: string }) =>
    client.post(`/approvals/${id}/review`, data),
  pendingCount: () => client.get('/approvals/pending-count'),
}
