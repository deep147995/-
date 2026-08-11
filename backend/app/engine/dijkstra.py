"""
扩展Dijkstra算法 — K最短路径 + 精确解验证
用于GA种群初始化和敏感性分析的快速评估
"""
import heapq
from typing import List, Dict, Set, Tuple
from collections import defaultdict


def find_k_shortest_paths(graph: dict, origin: int, dest: int, k: int = 10) -> List[List[int]]:
    """
    使用Yen's K-最短路径算法的简化版
    找到从origin到dest的k条不同路径（仅节点序列）
    """
    paths = []
    candidates = []

    # 第一条最短路径
    first_path = shortest_path(graph, origin, dest)
    if not first_path:
        return []
    paths.append(first_path)

    for ki in range(1, k):
        prev_path = paths[ki - 1]

        # 对前一条路径的每个节点作为偏离点
        for i in range(len(prev_path) - 1):
            spur_node = prev_path[i]
            root_path = prev_path[:i + 1]

            # 移除已用边
            removed_edges = []
            for p in paths:
                if len(p) > i and p[:i + 1] == root_path:
                    u, v = p[i], p[i + 1]
                    if (u, v) in graph:
                        removed_edges.append(((u, v), graph[(u, v)]))
                        del graph[(u, v)]

            # 从偏离点找最短路径
            spur_path = shortest_path(graph, spur_node, dest, set(root_path[:-1]))
            if spur_path:
                total_path = root_path[:-1] + spur_path
                if total_path not in paths and total_path not in [c[1] for c in candidates]:
                    cost = _path_cost(graph, total_path)
                    heapq.heappush(candidates, (cost, total_path))

            # 恢复移除的边
            for (key, val) in removed_edges:
                graph[key] = val

        if not candidates:
            break

        _, next_path = heapq.heappop(candidates)
        if next_path not in paths:
            paths.append(next_path)

    return paths


def shortest_path(graph: dict, origin: int, dest: int,
                  blocked_nodes: Set[int] = None) -> List[int]:
    """
    Dijkstra最短路径（仅节点序列）
    """
    if blocked_nodes is None:
        blocked_nodes = set()

    # 构建邻接表
    adj = defaultdict(list)
    for (f, t) in graph:
        if f not in blocked_nodes and t not in blocked_nodes:
            adj[f].append((t, 1))  # 单位权重

    if origin not in adj:
        return None

    dist = {origin: 0}
    prev = {origin: None}
    pq = [(0, origin)]
    visited = set()

    while pq:
        d, u = heapq.heappop(pq)
        if u in visited:
            continue
        visited.add(u)

        if u == dest:
            # 回溯路径
            path = []
            while u is not None:
                path.append(u)
                u = prev[u]
            return path[::-1]

        for v, w in adj.get(u, []):
            nd = d + w
            if v not in dist or nd < dist[v]:
                dist[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd, v))

    return None


def _path_cost(graph: dict, path: List[int]) -> float:
    """计算路径的近似成本"""
    cost = 0
    for i in range(len(path) - 1):
        key = (path[i], path[i + 1])
        if key in graph:
            arcs = graph[key]
            if arcs:
                cost += arcs[0].distance_km
            else:
                cost += 1000
        else:
            cost += 10000
    return cost


def all_pairs_reachable(graph: dict, nodes: List[int]) -> Dict[Tuple[int, int], bool]:
    """检查所有节点对是否可达"""
    reachable = {}
    for i in nodes:
        for j in nodes:
            if i != j:
                path = shortest_path(graph, i, j)
                reachable[(i, j)] = path is not None
    return reachable
