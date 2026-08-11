"""
染色体编码/解码模块
实现变长双序列编码（对应论文4.4.1节）
- route: 节点ID序列 [N01, N03, N07, N16]
- modes: 运输方式序列 ['rail', 'water', 'road']
"""
import random
from typing import List, Tuple


class Chromosome:
    """个体染色体：变长双序列编码"""

    def __init__(self, route: List[int], modes: List[str]):
        """
        Args:
            route: 节点ID序列，首尾为起终点
            modes: 运输方式序列，长度 = len(route) - 1
        """
        self.route = list(route)
        self.modes = list(modes)
        self.fitness = float('inf')

        # 确保长度一致
        if len(self.modes) != len(self.route) - 1:
            # 自动调整modes长度
            if len(self.modes) < len(self.route) - 1:
                self.modes.extend(['road'] * (len(self.route) - 1 - len(self.modes)))
            else:
                self.modes = self.modes[:len(self.route) - 1]

    def __repr__(self):
        return f"Chromosome(route={self.route}, modes={self.modes}, fitness={self.fitness:.2f})"

    def copy(self):
        """深拷贝"""
        c = Chromosome(list(self.route), list(self.modes))
        c.fitness = self.fitness
        return c

    def is_valid(self, graph: dict) -> bool:
        """检查染色体是否合法：每对相邻节点间须存在对应运输方式的弧段"""
        for i in range(len(self.route) - 1):
            from_id = self.route[i]
            to_id = self.route[i + 1]
            mode = self.modes[i]
            key = (from_id, to_id)
            if key not in graph:
                return False
            # 检查该弧段是否支持此运输方式
            arcs = graph[key]
            if not any(a.transport_mode == mode for a in arcs):
                return False
        return True

    def find_common_nodes(self, other: 'Chromosome') -> List[int]:
        """
        查找共同中间节点（排除起终点），用于单点交叉（4.4.1节）
        返回共同节点在self中的索引位置
        """
        common_indices = []
        for i in range(1, len(self.route) - 1):  # 排除起点和终点
            node = self.route[i]
            if node in other.route[1:-1]:
                common_indices.append(i)
        return common_indices

    def get_segments(self) -> List[Tuple[int, int, str]]:
        """返回分段列表: [(from_id, to_id, mode), ...]"""
        segments = []
        for i in range(len(self.route) - 1):
            segments.append((self.route[i], self.route[i + 1], self.modes[i]))
        return segments

    def has_mode_change_at(self, idx: int) -> bool:
        """检查在给定节点处是否有运输方式切换（换装点）"""
        if idx == 0 or idx >= len(self.route) - 1:
            return False
        return self.modes[idx - 1] != self.modes[idx]

    def get_transship_nodes(self) -> List[int]:
        """返回所有换装节点（运输方式发生变化的节点）"""
        nodes = []
        for i in range(1, len(self.route) - 1):
            if self.modes[i - 1] != self.modes[i]:
                nodes.append(self.route[i])
        return nodes

    @staticmethod
    def generate_random(origin: int, dest: int, graph: dict, max_len: int = 8) -> 'Chromosome':
        """
        随机生成一条从origin到dest的合法染色体
        使用随机游走 + 最短路径补全策略
        """
        route = [origin]
        current = origin
        visited = {origin}
        steps = 0

        while current != dest and steps < max_len:
            # 找到所有从current出发的邻居
            neighbors = set()
            for (f, t), arcs in graph.items():
                if f == current and t not in visited:
                    neighbors.add(t)

            if not neighbors:
                break

            if dest in neighbors:
                route.append(dest)
                break

            current = random.choice(list(neighbors))
            route.append(current)
            visited.add(current)
            steps += 1

        # 如果没到达终点，尝试DFS补全
        if route[-1] != dest:
            # 尝试用BFS找一条到dest的路径
            path = Chromosome._bfs_shortest(current, dest, graph, visited)
            if path:
                route.extend(path[1:])
            else:
                # 回退：直接用DFS
                route = [origin]
                path = Chromosome._dfs_to_dest(origin, dest, graph, set(), max_len + 3)
                if path:
                    route = path

        # 如果仍然不到终点，用已知连接补全
        if route[-1] != dest or len(route) < 2:
            return None

        # 随机分配运输方式
        modes = []
        for i in range(len(route) - 1):
            key = (route[i], route[i + 1])
            if key in graph:
                available = [a.transport_mode for a in graph[key]]
                modes.append(random.choice(available))
            else:
                modes.append('road')

        return Chromosome(route, modes)

    @staticmethod
    def _bfs_shortest(start: int, target: int, graph: dict, blocked: set) -> List[int]:
        """BFS最短路径"""
        from collections import deque
        queue = deque([[start]])
        visited = set(blocked)
        visited.add(start)

        while queue:
            path = queue.popleft()
            node = path[-1]
            if node == target:
                return path

            for (f, t) in graph:
                if f == node and t not in visited:
                    visited.add(t)
                    queue.append(path + [t])

        return None

    @staticmethod
    def _dfs_to_dest(current: int, dest: int, graph: dict, visited: set, max_depth: int) -> List[int]:
        """DFS搜索到目标"""
        if current == dest:
            return [current]
        if max_depth <= 0:
            return None
        visited.add(current)

        neighbors = set()
        for (f, t) in graph:
            if f == current and t not in visited:
                neighbors.add(t)

        for n in sorted(neighbors):  # 确定性遍历
            result = Chromosome._dfs_to_dest(n, dest, graph, visited, max_depth - 1)
            if result:
                return [current] + result

        visited.discard(current)
        return None
