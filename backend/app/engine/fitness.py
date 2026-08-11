"""
适应度计算模块 — 严格按论文公式(4.1)-(4.7)实现

目标函数: min Z = C_transport + C_transship + C_time + C_damage + C_penalty

C_transport: 运输成本 = Σ(运价 × 距离 × 重量)                        (4.1)
C_transship: 换装成本 = Σ(换装费用 × 重量)                           (4.2)
C_time:      时间成本 = α × max(0, T_total - T_deadline) × 货值        (4.3)
C_damage:    货损成本 = Σ(损耗率 × 距离 × 单位货值 × 重量)            (4.4-4.5)
C_penalty:   惩罚成本 = 拥堵节点附加费用                               (4.6)
综合:        Z = C_transport + C_transship + C_time + C_damage + C_penalty  (4.7)
"""
from typing import Dict, List, Tuple
from app.engine.chromosome import Chromosome


class FitnessCalculator:
    """适应度计算器 — 实现五部分综合成本函数"""

    # 换装模式映射
    TRANSSHIP_MODE_KEY = {
        ('rail', 'waterway'): 'rw',
        ('waterway', 'rail'): 'rw',
        ('road', 'rail'): 'rr',
        ('rail', 'road'): 'rr',
        ('road', 'waterway'): 'ww',
        ('waterway', 'road'): 'ww',
    }

    def __init__(self, weight_ton: float, value_per_ton: float, time_window_h: float,
                 nodes: Dict[int, any], modes: Dict[str, any],
                 time_penalty_weight: float = 1.2,
                 congestion_factor: float = 1.5):
        """
        Args:
            weight_ton: 货物重量(吨)
            value_per_ton: 货值(元/吨)
            time_window_h: 时效窗口(小时)
            nodes: {node_id: Node} 节点字典
            modes: {mode_code: TransportMode} 运输方式字典
            time_penalty_weight: 时间惩罚系数 α
            congestion_factor: 拥堵惩罚系数
        """
        self.weight_ton = weight_ton
        self.value_per_ton = value_per_ton
        self.time_window_h = time_window_h
        self.nodes = nodes
        self.modes = modes
        self.time_penalty_weight = time_penalty_weight
        self.congestion_factor = congestion_factor

    def evaluate(self, chrom: Chromosome, graph: dict) -> float:
        """
        计算综合适应度值（越小越好）
        返回: Z = Σ C_i
        """
        cost_detail = self.evaluate_detailed(chrom, graph)
        return cost_detail["total"]

    def evaluate_detailed(self, chrom: Chromosome, graph: dict) -> dict:
        """
        返回详细的成本分解（用于前端瀑布图和方案对比）
        """
        transport_cost = 0.0
        transship_cost = 0.0
        damage_cost = 0.0
        congestion_penalty = 0.0
        total_time = 0.0
        total_distance = 0.0
        total_carbon = 0.0
        segments = []

        for i in range(len(chrom.route) - 1):
            from_id = chrom.route[i]
            to_id = chrom.route[i + 1]
            mode = chrom.modes[i]
            key = (from_id, to_id)

            # 查找弧段
            arc = None
            if key in graph:
                for a in graph[key]:
                    if a.transport_mode == mode:
                        arc = a
                        break

            if arc is None:
                # 弧段不存在 → 大惩罚值
                return {"total": 1e9, "transport": 1e9, "transship": 0,
                        "time": 0, "damage": 0, "penalty": 0,
                        "total_time": 0, "total_distance": 0, "total_carbon": 0,
                        "segments": [], "error": "invalid_arc"}

            # === C_transport (4.1): 运输成本 = 运价 × 距离 × 重量 ===
            mode_params = self.modes.get(mode)
            if mode_params:
                seg_cost = mode_params.base_cost_per_km_ton * arc.distance_km * self.weight_ton
            else:
                seg_cost = arc.cost_per_ton * arc.distance_km * self.weight_ton

            transport_cost += seg_cost

            # 时间累加
            seg_time = arc.transit_time_h
            total_time += seg_time
            total_distance += arc.distance_km

            # 碳排放
            seg_carbon = arc.carbon_factor * arc.distance_km * self.weight_ton
            total_carbon += seg_carbon

            # === C_damage (4.4-4.5): 货损成本 = 损耗率 × 距离 × 单位货值 × 重量 ===
            if mode_params:
                damage_rate = mode_params.damage_rate_per_mil / 1000  # ‰ → 比例
                seg_damage = damage_rate * arc.distance_km * self.value_per_ton * self.weight_ton
                damage_cost += seg_damage

            # 拥堵惩罚
            from_node = self.nodes.get(from_id)
            if from_node and from_node.status in ('busy', 'congested'):
                queue_penalty = from_node.current_queue_h * self.congestion_factor * self.weight_ton * 10
                congestion_penalty += queue_penalty

            # 记录分段信息
            segments.append({
                "from_node_id": from_id,
                "from_node_name": self.nodes[from_id].name if from_id in self.nodes else str(from_id),
                "to_node_id": to_id,
                "to_node_name": self.nodes[to_id].name if to_id in self.nodes else str(to_id),
                "mode": mode,
                "mode_name": mode_params.mode_name if mode_params else mode,
                "distance_km": round(arc.distance_km, 2),
                "time_h": round(seg_time, 2),
                "cost": round(seg_cost, 2),
                "carbon_kg": round(seg_carbon, 2),
            })

        # === C_transship (4.2): 换装成本 = Σ(换装费用 × 重量) ===
        for i in range(1, len(chrom.route) - 1):
            prev_mode = chrom.modes[i - 1]
            curr_mode = chrom.modes[i]
            if prev_mode != curr_mode:
                node = self.nodes.get(chrom.route[i])
                if node:
                    ts_key = self.TRANSSHIP_MODE_KEY.get((prev_mode, curr_mode))
                    ts_cost_attr = f"transship_cost_{ts_key}" if ts_key else None
                    ts_time_attr = f"transship_time_{ts_key}" if ts_key else None

                    if ts_cost_attr and hasattr(node, ts_cost_attr):
                        ts_cost = getattr(node, ts_cost_attr, 0)
                        transship_cost += ts_cost * self.weight_ton / 20  # 转换为每吨费用
                    if ts_time_attr and hasattr(node, ts_time_attr):
                        ts_time = getattr(node, ts_time_attr, 0)
                        total_time += ts_time

        # === C_time (4.3): 时间成本 = α × max(0, T_total - T_deadline) × 货值 ===
        time_delay = max(0, total_time - self.time_window_h)
        time_cost = self.time_penalty_weight * time_delay * self.value_per_ton * self.weight_ton / 100

        # === C_penalty (4.6): 综合惩罚 ===
        penalty_cost = congestion_penalty
        if time_delay > 0:
            penalty_cost += time_delay * self.weight_ton * 50  # 超时附加费 50元/吨·小时

        # === 综合成本 (4.7) ===
        total = transport_cost + transship_cost + time_cost + damage_cost + penalty_cost

        return {
            "total": round(total, 2),
            "transport": round(transport_cost, 2),
            "transship": round(transship_cost, 2),
            "time": round(time_cost, 2),
            "damage": round(damage_cost, 2),
            "penalty": round(penalty_cost, 2),
            "total_time": round(total_time, 2),
            "total_distance": round(total_distance, 2),
            "total_carbon": round(total_carbon, 2),
            "segments": segments,
        }
