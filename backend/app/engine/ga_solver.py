"""
遗传算法主求解器 (对应论文4.4.1节)

核心算子:
- 编码: 变长双序列编码 (route节点序列 + modes运输方式序列)
- 选择: 锦标赛选择 (tournament_size=3)
- 交叉: 基于共同中间节点的单点交叉
- 变异: 三种变异算子（节点替换/路径重连/方式切换）
- 精英保留: 保留top-N个体直接进入下一代
- 停滞检测: 连续N代无改进则终止
"""
import random
import math
from typing import List, Dict, Callable, Optional
from app.engine.chromosome import Chromosome
from app.engine.fitness import FitnessCalculator


class GASolver:
    """遗传算法求解器"""

    def __init__(
        self,
        graph: dict,                        # {(from_id, to_id): [Arc, ...]}
        nodes: Dict[int, any],               # {node_id: Node}
        modes: Dict[str, any],               # {mode_code: TransportMode}
        pop_size: int = 100,
        max_generations: int = 200,
        crossover_rate: float = 0.80,
        mutation_rate: float = 0.15,
        elite_count: int = 5,
        tournament_size: int = 3,
        stagnation_limit: int = 30,
        progress_callback: Optional[Callable] = None,
    ):
        self.graph = graph
        self.nodes = nodes
        self.modes = modes
        self.pop_size = pop_size
        self.max_generations = max_generations
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate
        self.elite_count = elite_count
        self.tournament_size = tournament_size
        self.stagnation_limit = stagnation_limit
        self.progress_callback = progress_callback

        # 运行时状态
        self.population: List[Chromosome] = []
        self.fitnesses: List[float] = []
        self.convergence_history: List[dict] = []
        self.fitness_calc: Optional[FitnessCalculator] = None

    def evolve(self, origin_id: int, dest_id: int,
               fitness_calc: FitnessCalculator) -> List[tuple]:
        """
        运行GA进化，返回最优方案列表

        Args:
            origin_id: 起点节点ID
            dest_id: 终点节点ID
            fitness_calc: 适应度计算器

        Returns:
            [(Chromosome, cost_detail_dict), ...] 按适应度排序的方案列表
        """
        self.fitness_calc = fitness_calc
        self.convergence_history = []

        # Step 1: 初始化种群
        self.population = self._initialize_population(origin_id, dest_id)
        if not self.population:
            return []

        # Step 2: 评估初始种群
        self.fitnesses = [self._evaluate(ind) for ind in self.population]

        # Step 3: 进化迭代
        best_overall = None
        best_fitness_overall = float('inf')
        stagnation_counter = 0

        for gen in range(self.max_generations):
            # 排序
            paired = list(zip(self.fitnesses, self.population))
            paired.sort(key=lambda x: x[0])
            sorted_fitnesses = [p[0] for p in paired]
            sorted_pop = [p[1] for p in paired]

            best_fitness = sorted_fitnesses[0]
            avg_fitness = sum(sorted_fitnesses) / len(sorted_fitnesses)
            worst_fitness = sorted_fitnesses[-1]

            # 记录收敛数据
            self.convergence_history.append({
                "generation": gen,
                "best_fitness": round(best_fitness, 2),
                "avg_fitness": round(avg_fitness, 2),
                "worst_fitness": round(worst_fitness, 2),
            })

            # 进度回调
            if self.progress_callback:
                self.progress_callback(gen, best_fitness, avg_fitness, self.max_generations)

            # 检查改进
            if best_fitness < best_fitness_overall - 0.01:
                best_fitness_overall = best_fitness
                best_overall = sorted_pop[0].copy()
                stagnation_counter = 0
            else:
                stagnation_counter += 1

            # 早停
            if stagnation_counter >= self.stagnation_limit:
                break

            # Step 4: 创建下一代
            new_pop = []

            # 精英保留
            for i in range(min(self.elite_count, len(sorted_pop))):
                new_pop.append(sorted_pop[i].copy())

            # 选择、交叉、变异
            while len(new_pop) < self.pop_size:
                # 锦标赛选择
                p1 = self._tournament_select(sorted_pop, sorted_fitnesses)
                p2 = self._tournament_select(sorted_pop, sorted_fitnesses)

                # 交叉
                if random.random() < self.crossover_rate:
                    c1, c2 = self._crossover(p1, p2)
                else:
                    c1, c2 = p1.copy(), p2.copy()

                # 变异
                if random.random() < self.mutation_rate:
                    c1 = self._mutate(c1)
                if random.random() < self.mutation_rate:
                    c2 = self._mutate(c2)

                # 修复
                c1 = self._repair(c1, origin_id, dest_id)
                c2 = self._repair(c2, origin_id, dest_id)

                new_pop.append(c1)
                if len(new_pop) < self.pop_size:
                    new_pop.append(c2)

            # 截断
            self.population = new_pop[:self.pop_size]
            self.fitnesses = [self._evaluate(ind) for ind in self.population]

        # Step 5: 返回去重后的最优方案
        return self._get_top_solutions(5, origin_id, dest_id)

    def _initialize_population(self, origin_id: int, dest_id: int) -> List[Chromosome]:
        """初始化种群：混合策略生成"""
        population = []
        attempts = 0
        max_attempts = self.pop_size * 5

        while len(population) < self.pop_size and attempts < max_attempts:
            attempts += 1
            chrom = Chromosome.generate_random(origin_id, dest_id, self.graph, max_len=8)
            if chrom and chrom.is_valid(self.graph):
                # 去重
                route_key = tuple(chrom.route + [f"M_{m}" for m in chrom.modes])
                if not any(tuple(p.route + [f"M_{m}" for m in p.modes]) == route_key for p in population):
                    population.append(chrom)

        # 补充直接路径
        if (origin_id, dest_id) in self.graph:
            for arc in self.graph[(origin_id, dest_id)]:
                if len(population) < self.pop_size:
                    chrom = Chromosome([origin_id, dest_id], [arc.transport_mode])
                    population.append(chrom)

        return population

    def _evaluate(self, chrom: Chromosome) -> float:
        """计算适应度值（越小越好）"""
        if chrom.fitness < float('inf') - 1:
            return chrom.fitness
        result = self.fitness_calc.evaluate_detailed(chrom, self.graph)
        chrom.fitness = result["total"]
        return chrom.fitness

    def _tournament_select(self, sorted_pop: List[Chromosome],
                           sorted_fitnesses: List[float]) -> Chromosome:
        """锦标赛选择：随机选tournament_size个，返回最优"""
        indices = random.sample(range(len(sorted_pop)),
                               min(self.tournament_size, len(sorted_pop)))
        best_idx = min(indices, key=lambda i: sorted_fitnesses[i])
        return sorted_pop[best_idx]

    def _crossover(self, p1: Chromosome, p2: Chromosome) -> tuple:
        """
        基于共同中间节点的单点交叉（4.4.1节）
        1. 找到p1和p2的共同节点（排除起终点）
        2. 随机选一个共同节点作为交叉点
        3. 交换交叉点之后的子路径
        """
        common_indices = p1.find_common_nodes(p2)

        if not common_indices:
            return p1.copy(), p2.copy()

        # 随机选共同节点的索引位置
        idx1 = random.choice(common_indices)
        cross_node = p1.route[idx1]
        idx2 = p2.route.index(cross_node)

        # 生成子代
        child1_route = p1.route[:idx1 + 1] + p2.route[idx2 + 1:]
        child2_route = p2.route[:idx2 + 1] + p1.route[idx1 + 1:]

        # 调整modes长度
        child1_modes = p1.modes[:idx1] + p2.modes[idx2:]
        child2_modes = p2.modes[:idx2] + p1.modes[idx1:]

        # 确保modes长度正确
        child1_modes = self._fix_modes_length(child1_route, child1_modes)
        child2_modes = self._fix_modes_length(child2_route, child2_modes)

        return (
            Chromosome(child1_route, child1_modes),
            Chromosome(child2_route, child2_modes),
        )

    def _mutate(self, ind: Chromosome) -> Chromosome:
        """三种变异算子随机应用"""
        r = random.random()

        if r < 0.33:
            # 算子1：运输方式切换
            return self._mutate_mode_flip(ind)
        elif r < 0.66:
            # 算子2：中间节点替换
            return self._mutate_node_substitution(ind)
        else:
            # 算子3：路径重连
            return self._mutate_reroute(ind)

    def _mutate_mode_flip(self, ind: Chromosome) -> Chromosome:
        """变异算子1：随机切换某段的运输方式"""
        if len(ind.modes) == 0:
            return ind

        idx = random.randint(0, len(ind.modes) - 1)
        key = (ind.route[idx], ind.route[idx + 1])
        if key in self.graph:
            available = [a.transport_mode for a in self.graph[key]]
            if len(available) > 1:
                new_modes = list(ind.modes)
                current = new_modes[idx]
                alternatives = [m for m in available if m != current]
                if alternatives:
                    new_modes[idx] = random.choice(alternatives)
                    return Chromosome(list(ind.route), new_modes)
        return ind

    def _mutate_node_substitution(self, ind: Chromosome) -> Chromosome:
        """变异算子2：替换一个中间节点"""
        if len(ind.route) <= 2:
            return ind

        idx = random.randint(1, len(ind.route) - 2)
        prev_node = ind.route[idx - 1]
        next_node = ind.route[idx + 1]

        # 找同时连接prev和next的中间节点
        candidates = set()
        for (f, t) in self.graph:
            if f == prev_node and t != next_node:
                for (f2, t2) in self.graph:
                    if f2 == t and t2 == next_node:
                        candidates.add(t)
                        break

        if candidates:
            new_route = list(ind.route)
            new_route[idx] = random.choice(list(candidates))
            new_modes = self._fix_modes_length(new_route, list(ind.modes))
            return Chromosome(new_route, new_modes)

        return ind

    def _mutate_reroute(self, ind: Chromosome) -> Chromosome:
        """变异算子3：随机重连两个不相邻节点之间的路径"""
        if len(ind.route) <= 3:
            # 尝试插入节点
            return self._try_insert_node(ind)

        # 随机选两个不相邻的节点，用随机路径重连
        i = random.randint(0, len(ind.route) - 3)
        j = random.randint(i + 2, len(ind.route) - 1)

        start = ind.route[i]
        end = ind.route[j]

        # BFS找新路径
        new_subpath = Chromosome._bfs_shortest(start, end, self.graph, set())
        if new_subpath and len(new_subpath) >= 2:
            new_route = ind.route[:i] + new_subpath[1:-1] + ind.route[j:]
            new_modes = self._fix_modes_length(new_route, list(ind.modes))
            return Chromosome(new_route, new_modes)

        return ind

    def _try_insert_node(self, ind: Chromosome) -> Chromosome:
        """尝试在路径中插入一个中间节点"""
        if len(ind.route) < 2:
            return ind
        idx = random.randint(0, len(ind.route) - 2)
        a, b = ind.route[idx], ind.route[idx + 1]

        # 找a→X→b的中间节点X
        candidates = set()
        for (f, t) in self.graph:
            if f == a:
                for (f2, t2) in self.graph:
                    if f2 == t and t2 == b:
                        candidates.add(t)
                        break

        if candidates:
            new_route = ind.route[:idx + 1] + [random.choice(list(candidates))] + ind.route[idx + 1:]
            new_modes = self._fix_modes_length(new_route, list(ind.modes))
            return Chromosome(new_route, new_modes)
        return ind

    def _repair(self, ind: Chromosome, origin_id: int, dest_id: int) -> Chromosome:
        """修复不合法的染色体"""
        # 确保起点正确
        if ind.route[0] != origin_id:
            ind.route[0] = origin_id
        # 确保终点正确
        if ind.route[-1] != dest_id:
            ind.route[-1] = dest_id

        # 检查每段弧的连通性并修复
        repaired_route = [ind.route[0]]
        repaired_modes = []

        for i in range(len(ind.route) - 1):
            from_n = ind.route[i]
            to_n = ind.route[i + 1]
            key = (from_n, to_n)

            if key in self.graph:
                repaired_route.append(to_n)
                if i < len(ind.modes):
                    mode = ind.modes[i]
                    # 确保mode在弧段上可用
                    available = [a.transport_mode for a in self.graph[key]]
                    if mode in available:
                        repaired_modes.append(mode)
                    else:
                        repaired_modes.append(random.choice(available))
                else:
                    available = [a.transport_mode for a in self.graph[key]]
                    repaired_modes.append(random.choice(available))
            else:
                # 插入BFS路径
                bridge = Chromosome._bfs_shortest(from_n, to_n, self.graph, set())
                if bridge and len(bridge) >= 2:
                    for j in range(len(bridge) - 1):
                        repaired_route.append(bridge[j + 1])
                        bkey = (bridge[j], bridge[j + 1])
                        if bkey in self.graph:
                            available = [a.transport_mode for a in self.graph[bkey]]
                            repaired_modes.append(random.choice(available))
                        else:
                            repaired_modes.append('road')
                else:
                    # 无法修复，保持原样但标记大惩罚
                    repaired_route.append(to_n)
                    repaired_modes.append('road')

        # 去重连续重复节点
        dedup_route = [repaired_route[0]]
        dedup_modes = []
        for i in range(1, len(repaired_route)):
            if repaired_route[i] != dedup_route[-1]:
                dedup_route.append(repaired_route[i])
                if i - 1 < len(repaired_modes):
                    dedup_modes.append(repaired_modes[i - 1])

        if len(dedup_route) < 2:
            return ind

        # 确保mode序列长度 = route长度 - 1
        dedup_modes = self._fix_modes_length(dedup_route, dedup_modes)

        return Chromosome(dedup_route, dedup_modes)

    def _fix_modes_length(self, route: List[int], modes: List[str]) -> List[str]:
        """修正modes长度 = len(route) - 1"""
        target_len = len(route) - 1
        if len(modes) < target_len:
            # 补充默认mode
            for i in range(len(modes), target_len):
                key = (route[i], route[i + 1])
                if key in self.graph:
                    modes.append(self.graph[key][0].transport_mode)
                else:
                    modes.append('road')
        elif len(modes) > target_len:
            modes = modes[:target_len]
        return modes

    def _get_top_solutions(self, n: int, origin_id: int, dest_id: int) -> List[tuple]:
        """获取去重后的top-n最优方案"""
        unique_solutions = []
        seen_keys = set()

        # 评估并排序
        scored = []
        for ind in self.population:
            if ind.route[0] == origin_id and ind.route[-1] == dest_id:
                detail = self.fitness_calc.evaluate_detailed(ind, self.graph)
                if detail.get("error") != "invalid_arc":
                    scored.append((ind, detail))

        scored.sort(key=lambda x: x[1]["total"])

        for ind, detail in scored:
            route_key = tuple(ind.route + [f"M_{m}" for m in ind.modes])
            if route_key not in seen_keys:
                seen_keys.add(route_key)
                unique_solutions.append((ind, detail))
                if len(unique_solutions) >= n:
                    break

        return unique_solutions
