"""
大宗货物换装优化适应度计算 (Ch3)

目标函数: min Z = C_transport + C_transship + C_capacity_penalty

C_transport:   运输成本 = Σ(运价 × 距离 × 运量)
C_transship:   换装成本 = Σ(枢纽换装费用 × 运量)
C_capacity:    枢纽容量约束惩罚（超容时大幅加权）

兼容 GASolver API: 实现 evaluate() 和 evaluate_detailed()
图格式: {(from_id, to_id): [Arc, ...]}（与 FitnessCalculator 一致）
"""
from typing import Dict, List
import math
from app.engine.chromosome import Chromosome


class BulkFitnessCalculator:
    """大宗换装适应度计算器 — 运输 + 换装 + 枢纽容量约束"""

    TRANSSHIP_MODE_KEY = {
        ('rail', 'waterway'): 'rw',
        ('waterway', 'rail'): 'rw',
        ('road', 'rail'): 'rr',
        ('rail', 'road'): 'rr',
        ('road', 'waterway'): 'ww',
        ('waterway', 'road'): 'ww',
    }

    def __init__(self, weight_ton: float, batch_size_ton: float, transship_limit: int,
                 nodes: Dict[int, any], modes: Dict[str, any],
                 capacity_penalty_factor: float = 2.0):
        """
        Args:
            weight_ton: 总货重（吨）
            batch_size_ton: 单批次运输量（吨）
            transship_limit: 最大换装次数
            nodes: {node_id: Node} 节点字典
            modes: {mode_code: TransportMode} 运输方式字典
            capacity_penalty_factor: 容量约束惩罚因子
        """
        self.weight_ton = weight_ton
        self.batch_size_ton = batch_size_ton if batch_size_ton > 0 else weight_ton
        self.transship_limit = transship_limit
        self.nodes = nodes
        self.modes = modes
        self.capacity_penalty_factor = capacity_penalty_factor
        self.num_batches = max(1, math.ceil(weight_ton / self.batch_size_ton))

    def evaluate(self, chrom: Chromosome, graph: dict) -> float:
        """计算综合适应度值（越小越好）— 兼容 GASolver API"""
        cost_detail = self.evaluate_detailed(chrom, graph)
        return cost_detail["total"]

    def evaluate_detailed(self, chrom: Chromosome, graph: dict) -> dict:
        """
        返回详细的成本分解 — 兼容 GASolver API
        图格式: {(from_id, to_id): [Arc, ...]}
        """
        transport_cost = 0.0
        transship_cost = 0.0
        total_time = 0.0
        total_distance = 0.0
        total_carbon = 0.0
        segments = []

        # === C_transport: 运输成本 ===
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
                return {"total": 1e9, "transport": 1e9, "transship": 0,
                        "penalty": 0, "total_time": 0, "total_distance": 0,
                        "total_carbon": 0, "segments": [], "error": "invalid_arc"}

            mode_params = self.modes.get(mode)
            if mode_params:
                seg_cost = mode_params.base_cost_per_km_ton * arc.distance_km * self.weight_ton
            else:
                seg_cost = arc.cost_per_ton * arc.distance_km * self.weight_ton

            transport_cost += seg_cost

            seg_time = arc.transit_time_h
            total_time += seg_time
            total_distance += arc.distance_km

            seg_carbon = arc.carbon_factor * arc.distance_km * self.weight_ton
            total_carbon += seg_carbon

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

        # === C_transship: 换装成本 ===
        transship_count = 0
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
                        transship_cost += ts_cost * self.weight_ton / 20
                    else:
                        transship_cost += 50 * (self.weight_ton / 20)

                    if ts_time_attr and hasattr(node, ts_time_attr):
                        ts_time = getattr(node, ts_time_attr, 0)
                        total_time += ts_time

                    transship_count += 1

        # 超过换装次数限制，加惩罚
        if transship_count > self.transship_limit:
            transship_cost *= (1 + 0.5 * (transship_count - self.transship_limit))

        # === C_capacity: 枢纽容量约束惩罚 ===
        capacity_penalty = 0.0
        node_mode_load: Dict[int, Dict[str, float]] = {}
        for i in range(len(chrom.route) - 1):
            u = chrom.route[i]
            mode_code = chrom.modes[i]
            if u not in node_mode_load:
                node_mode_load[u] = {}
            node_mode_load[u][mode_code] = node_mode_load[u].get(mode_code, 0) + self.weight_ton

        for node_id, mode_loads in node_mode_load.items():
            node = self.nodes.get(node_id)
            if node is None:
                continue
            for mode_code, load in mode_loads.items():
                capacity_attr = f"capacity_{mode_code}"
                capacity = getattr(node, capacity_attr, float("inf"))
                if capacity > 0 and load > capacity:
                    excess = (load - capacity) / capacity
                    capacity_penalty += excess * self.capacity_penalty_factor * 10000
                if getattr(node, "status", "normal") in ("busy", "congested"):
                    capacity_penalty += self.weight_ton * 0.1

        # === 综合成本 ===
        total = transport_cost + transship_cost + capacity_penalty

        return {
            "total": round(total, 2),
            "transport": round(transport_cost, 2),
            "transship": round(transship_cost, 2),
            "penalty": round(capacity_penalty, 2),
            "total_time": round(total_time, 2),
            "total_distance": round(total_distance, 2),
            "total_carbon": round(total_carbon, 2),
            "segments": segments,
        }
