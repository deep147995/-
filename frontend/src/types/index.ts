/** TypeScript 类型定义 */

// 认证
export interface User {
  id: number; username: string; email: string; role: string; created_at?: string
}

export interface LoginRequest {
  username: string; password: string
}

export interface RegisterRequest {
  email: string; username: string; password: string; confirm_password: string
}

export interface TokenResponse {
  access_token: string; token_type: string; user: User
}

// 网络
export interface Node {
  id: number; code: string; name: string; city: string
  node_type: string; facility_type: string
  lat: number; lng: number
  capacity_rail: number; capacity_water: number; capacity_road: number
  current_queue_h: number; status: string
  capacity?: Record<string, CapacityInfo>
  overall_utilization_pct?: number
}

export interface CapacityInfo {
  used: number; total: number; utilization_pct: number
}

export interface Arc {
  id: number; from_node_id: number; to_node_id: number
  transport_mode: string; distance_km: number
  transit_time_h: number; cost_per_teu: number; cost_per_ton: number
  speed_kmh: number; carbon_factor: number
}

// 订单
export interface Order {
  id: number; order_no: string; cargo_name: string
  cargo_category_id?: number; cargo_category_name?: string
  weight_ton: number; volume_teu: number; value_per_ton: number
  origin_node_id: number; origin_name?: string
  destination_node_id: number; destination_name?: string
  time_window_h: number; is_urgent: boolean; status: string
  created_at?: string; updated_at?: string
}

export interface OrderCreate {
  cargo_name: string; cargo_category_id?: number
  weight_ton: number; volume_teu: number; value_per_ton: number
  origin_node_id: number; destination_node_id: number
  time_window_h: number; is_urgent: boolean
}

// 优化
export interface GAParams {
  pop_size: number; max_generations: number
  crossover_rate: number; mutation_rate: number
  elite_count: number; tournament_size: number
  stagnation_limit: number
}

export interface TaskStatus {
  task_id: string; status: string; progress: number
  current_gen: number; total_generations: number; message: string
  best_fitness?: number
}

export interface RouteSegment {
  from_node_id: number; from_node_name: string
  to_node_id: number; to_node_name: string
  mode: string; mode_name: string
  distance_km: number; time_h: number; cost: number; carbon_kg: number
}

export interface SchemeResult {
  id: number; order_id: number; scheme_rank: number
  route_sequence: number[]; mode_sequence: string[]
  total_cost: number; transport_cost: number; transship_cost: number
  time_cost: number; damage_cost: number; penalty_cost: number
  total_time_h: number; total_distance_km: number; total_carbon_kg: number
  convergence_data: ConvergencePoint[]
  route_segments: RouteSegment[]
  is_joint: boolean; related_order_ids: number[]
}

export interface ConvergencePoint {
  generation: number; best_fitness: number
  avg_fitness: number; worst_fitness: number
}

// 敏感性分析
export interface SensitivityResult {
  param_name: string; param_values: number[]
  optimal_costs: number[]; optimal_times: number[]
  results: SensitivityPoint[]
  switch_points: SwitchPoint[]
}

export interface SensitivityPoint {
  param_value: number; total_cost: number
  total_time_h: number; total_carbon_kg: number
  mode_sequence: string[]; route_nodes: number[]
}

export interface SwitchPoint {
  param_value: number; prev_modes: string[]
  curr_modes: string[]; cost_change: number
}

// 运单
export interface Waybill {
  id: number; waybill_no: string; order_id: number; result_id: number
  shipper: string; consignee: string; mto: string
  container_type: string; route_json: any[]
  hash_signature: string; status: string
  issued_at?: string; created_at?: string
}

// 通用
export interface ApiResponse<T> {
  code: number; message: string; data: T
}

export interface PaginatedData<T> {
  items: T[]; total: number; page: number; page_size: number
}
