"""
敏感性分析引擎 — 参数扫描寻找方案切换的临界点
用于前端敏感性分析工作台的实时数据生成
"""
from typing import List, Dict, Callable
import copy


class SensitivityAnalyzer:
    """敏感性分析器：对关键参数进行扫描，记录最优方案变化"""

    def __init__(self, graph: dict, nodes: Dict[int, any], modes: Dict[str, any],
                 base_order_params: dict, ga_params: dict):
        """
        Args:
            graph: 网络图
            nodes: 节点字典
            modes: 运输方式字典
            base_order_params: 基础订单参数
            ga_params: GA参数
        """
        self.graph = graph
        self.nodes = nodes
        self.modes = modes
        self.base_params = base_order_params
        self.ga_params = ga_params

    def sweep(self, param_name: str, param_range: List[float], steps: int = 10) -> List[dict]:
        """
        参数扫描

        Args:
            param_name: 参数名 (value_per_ton, time_window_h, damage_rate_multiplier)
            param_range: [min_value, max_value]
            steps: 步数

        Returns:
            [{param_value, total_cost, total_time, total_carbon, mode_seq, route_nodes}, ...]
        """
        if steps < 2:
            steps = 2

        values = _linspace(param_range[0], param_range[1], steps)
        results = []

        for val in values:
            # 修改参数
            modified_params = copy.deepcopy(self.base_params)
            modified_params[param_name] = val

            # 快速评估（用Dijkstra + 贪心而非完整GA，保证响应速度）
            result = self._quick_evaluate(modified_params)
            results.append({
                "param_value": round(val, 2),
                "total_cost": result["total_cost"],
                "total_time_h": result["total_time"],
                "total_carbon_kg": result["total_carbon"],
                "mode_sequence": result["mode_sequence"],
                "route_nodes": result["route_nodes"],
            })

        # 检测方案切换临界点
        switch_points = self._detect_switches(results)

        return {
            "param_name": param_name,
            "param_values": [r["param_value"] for r in results],
            "optimal_costs": [r["total_cost"] for r in results],
            "optimal_times": [r["total_time_h"] for r in results],
            "results": results,
            "switch_points": switch_points,
        }

    def _quick_evaluate(self, params: dict) -> dict:
        """
        快速评估（贪心算法 + Dijkstra，用于敏感性分析的快速响应）
        选择成本最低的路径-方式组合
        """
        from app.engine.dijkstra import find_k_shortest_paths
        from app.engine.chromosome import Chromosome
        from app.engine.fitness import FitnessCalculator

        origin = params.get("origin_node_id", 1)
        dest = params.get("destination_node_id", 16)

        # 找K条候选路径
        paths = find_k_shortest_paths(self.graph, origin, dest, k=5)
        if not paths:
            return {"total_cost": 0, "total_time": 0, "total_carbon": 0,
                    "mode_sequence": [], "route_nodes": []}

        # 对每条路径枚举可能的运输方式组合
        fitness_calc = FitnessCalculator(
            weight_ton=params.get("weight_ton", 100),
            value_per_ton=params.get("value_per_ton", 22000),
            time_window_h=params.get("time_window_h", 72),
            nodes=self.nodes,
            modes=self.modes,
        )

        best_detail = None
        best_cost = float('inf')

        for path in paths:
            # 贪心方式分配：每段选单位成本最低的运输方式
            modes = []
            valid = True
            for i in range(len(path) - 1):
                key = (path[i], path[i + 1])
                if key in self.graph:
                    arcs = self.graph[key]
                    # 选运费最低的方式
                    best_arc = min(arcs, key=lambda a: a.cost_per_ton)
                    modes.append(best_arc.transport_mode)
                else:
                    valid = False
                    break

            if valid and len(modes) == len(path) - 1:
                chrom = Chromosome(path, modes)
                detail = fitness_calc.evaluate_detailed(chrom, self.graph)
                if detail["total"] < best_cost:
                    best_cost = detail["total"]
                    best_detail = detail
                    best_detail["mode_sequence"] = modes
                    best_detail["route_nodes"] = path

        if best_detail:
            return best_detail
        return {"total_cost": 0, "total_time": 0, "total_carbon": 0,
                "mode_sequence": [], "route_nodes": []}

    def _detect_switches(self, results: List[dict]) -> List[dict]:
        """
        检测方案切换临界点
        当mode_sequence发生变化时，标记为切换点
        """
        switches = []
        for i in range(1, len(results)):
            prev_modes = tuple(results[i - 1].get("mode_sequence", []))
            curr_modes = tuple(results[i].get("mode_sequence", []))
            if prev_modes != curr_modes:
                switches.append({
                    "param_value": results[i]["param_value"],
                    "prev_modes": list(prev_modes),
                    "curr_modes": list(curr_modes),
                    "cost_change": round(results[i]["total_cost"] - results[i - 1]["total_cost"], 2),
                })
        return switches


def _linspace(start: float, stop: float, num: int) -> List[float]:
    """生成均匀分布的值"""
    if num <= 1:
        return [start]
    step = (stop - start) / (num - 1)
    return [start + step * i for i in range(num)]
