/** TypeScript 类型定义 — 多式联运路径智能查询平台 */

// ====== 认证 ======
export interface User {
  id: number; username: string; email: string; role: string
  company_name?: string; phone?: string; credit_code?: string
  created_at?: string
}

export interface LoginRequest {
  username: string; password: string
}

export interface RegisterRequest {
  email: string; username: string; password: string; confirm_password: string
  role?: string; company_name?: string; phone?: string; credit_code?: string
}

export interface TokenResponse {
  access_token: string; token_type: string; user: User
}

// ====== 网络 ======
export interface NodeInfo {
  id: number; code: string; name: string; city: string
  node_type: string; facility_type: string
  lat: number; lng: number
  capacity_rail: number; capacity_water: number; capacity_road: number
  transship_time_rw?: number; transship_time_rr?: number; transship_time_ww?: number
  transship_cost_rw?: number; transship_cost_rr?: number; transship_cost_ww?: number
  current_queue_h: number; status: string
  capacity?: Record<string, { total: number }>
  total_capacity?: number
  transship?: Record<string, { time_h: number; cost: number }>
}

// ====== 路径查询 ======
export interface RouteSearchRequest {
  origin_city: string; dest_city: string
  cargo_type: string; weight_ton: number
  max_transship: number
}

export interface RouteSegment {
  from_node_id: number; from_node_name: string
  to_node_id: number; to_node_name: string
  transport_mode: string; mode_label: string
  distance_km: number; transit_time_h: number
  cost_per_ton: number; carbon_kg: number
}

export interface RouteResult {
  id: string; name: string
  origin_city: string; dest_city: string
  path_nodes: number[]; path_names: string[]
  mode_sequence: string[]; mode_labels: string[]; mode_icons: string[]
  segments: RouteSegment[]
  total_cost_per_ton: number; total_time_h: number
  total_distance_km: number; total_carbon_kg: number
  transship_count: number
  transport_cost: number; transship_cost: number; total_cost: number
  labels: string[]
  schedule_note: string; is_template: boolean
}

export interface RouteDetail {
  route: RouteResult
  cost_breakdown_table: Array<{
    segment: string; mode: string; distance: string
    time: string; cost: string; carbon: string
  }>
  timeline: Array<{
    step: number; node: string; action: string; time: string; mode: string
  }>
  schedule_reference: string[]
}

// ====== 询价报价 ======
export interface InquiryItem {
  id: number; inquiry_no: string
  shipper_id: number; shipper_name?: string
  cargo_name: string; cargo_type: string; weight_ton: number
  origin_city: string; dest_city: string
  origin_node_id?: number; dest_node_id?: number
  desired_price?: number; desired_time_h?: number
  route_ref?: any; status: string
  quotation_count: number
  quotations?: QuotationItem[]
  created_at?: string
}

export interface QuotationItem {
  id: number; inquiry_id: number
  carrier_id: number; carrier_name?: string
  price_per_ton: number; total_price: number
  available_days: number; valid_until?: string
  note: string; status: string
  created_at?: string
}

// ====== 运输订单 ======
export interface ShipmentItem {
  id: number; shipment_no: string
  inquiry_id?: number; quotation_id?: number
  shipper_id: number; shipper_name?: string
  carrier_id?: number; carrier_name?: string
  route_info: any; cargo_info: any
  total_cost: number; status: string
  need_approval?: boolean
  events: ShipmentEvent[]
  created_at?: string; updated_at?: string
}

export interface ShipmentEvent {
  id: number; shipment_id: number
  node_name: string; event_type: string
  location: string; timestamp?: string
  note: string; label: string
}

// ====== 城市 ======
export interface CityOption {
  city: string; node_ids: number[]; node_names: string[]
}

// ====== 看板统计 ======
export interface PlatformStats {
  total_inquiries: number; open_inquiries: number
  total_shipments: number; in_transit_shipments: number
  delivered_shipments: number
  total_route_templates: number
  active_nodes: number; active_arcs: number
}

// ====== 通用 ======
export interface ApiResponse<T> {
  code: number; message: string; data: T
}

export interface PaginatedData<T> {
  items: T[]; total: number; page: number; page_size: number
}
