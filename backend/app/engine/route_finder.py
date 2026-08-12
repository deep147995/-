"""
多式联运路径查找引擎 — 规则引擎 + Dijkstra KSP 混合方案
替代 GA 优化器，面向实际业务查询场景
"""
import json
from typing import List, Dict, Optional, Tuple
from collections import defaultdict
from app.engine.dijkstra import find_k_shortest_paths, shortest_path

# 模式标签映射
MODE_LABEL = {"road": "公路", "rail": "铁路", "waterway": "水路"}
MODE_ICON = {"road": "🚛", "rail": "🚆", "waterway": "🚢"}

# 换装节点能力映射 — 哪些节点支持哪些换装组合
TRANSSHIP_CAPABILITY = {
    "rw": "铁↔水", "rr": "公↔铁", "ww": "公↔水"
}


def load_graph_from_db(db) -> Tuple[Dict, Dict, Dict]:
    """
    从数据库加载网络图。
    返回: (graph, nodes_map, modes_map)
      graph: {(from_id, to_id): [Arc, ...]}
      nodes_map: {node_id: Node}
      modes_map: {mode_code: TransportMode}
    """
    from app.models.network import Node, Arc
    from app.models.transport import TransportMode

    nodes = {n.id: n for n in db.query(Node).filter(Node.is_active == True).all()}
    arcs = db.query(Arc).filter(Arc.is_active == True).all()
    modes = {m.mode_code: m for m in db.query(TransportMode).filter(TransportMode.is_active == True).all()}

    graph = defaultdict(list)
    for a in arcs:
        graph[(a.from_node_id, a.to_node_id)].append(a)

    return dict(graph), nodes, modes


def find_routes(
    graph: Dict, nodes: Dict, modes: Dict,
    origin_city: str, dest_city: str,
    cargo_type: str = "general", weight_ton: float = 100,
    max_transship: int = 3, k: int = 10,
) -> List[Dict]:
    """
    主查询入口：根据起终点城市、货物品类、重量，返回所有可行路径方案。

    策略：
      1. 根据城市名匹配起点/终点节点
      2. 使用 Yen's KSP 找 k 条节点路径
      3. 为每条节点路径枚举可行的运输方式组合
      4. 计算费用、时间、碳排放
      5. 排序并打标签
    """
    matching_origins = [nid for nid, n in nodes.items() if origin_city in n.city]
    matching_dests = [nid for nid, n in nodes.items() if dest_city in n.city]

    if not matching_origins or not matching_dests:
        return []

    results = []
    seen_paths = set()

    for oid in matching_origins:
        for did in matching_dests:
            if oid == did:
                continue
            # Yen's KSP 用于找节点序列
            node_paths = find_k_shortest_paths(graph, oid, did, k=k)
            if not node_paths:
                # 回退到简单 Dijkstra
                sp = shortest_path(graph, oid, did)
                if sp:
                    node_paths = [sp]

            for path in node_paths:
                if len(path) < 2:
                    continue
                path_key = tuple(path)
                if path_key in seen_paths:
                    continue
                seen_paths.add(path_key)

                # 枚举每个弧段的可行运输方式
                mode_combos = _enumerate_mode_combos(graph, path, max_transship)
                for mode_seq in mode_combos:
                    route = _build_route(graph, nodes, modes, path, mode_seq,
                                         origin_city, dest_city, weight_ton)
                    if route:
                        results.append(route)

    # 去重排序
    results = _deduplicate_results(results)
    results.sort(key=lambda r: r["total_cost_per_ton"])

    # 打标签
    if results:
        _apply_labels(results)

    return results[:10]


def find_routes_from_templates(db, origin_city: str, dest_city: str,
                                cargo_type: str = "general", weight_ton: float = 100) -> List[Dict]:
    """从预置路径模板中匹配查询"""
    from app.models.route_template import RouteTemplate
    from app.models.network import Node, Arc
    from app.models.transport import TransportMode

    templates = db.query(RouteTemplate).filter(
        RouteTemplate.origin_city.contains(origin_city),
        RouteTemplate.dest_city.contains(dest_city),
        RouteTemplate.is_active == 1,
    ).all()

    nodes_map = {n.id: n for n in db.query(Node).all()}
    modes_map = {m.mode_code: m for m in db.query(TransportMode).all()}

    # 构建 graph 用于填充详细分段
    arcs = db.query(Arc).filter(Arc.is_active == True).all()
    graph = defaultdict(list)
    for a in arcs:
        graph[(a.from_node_id, a.to_node_id)].append(a)

    results = []
    for t in templates:
        cargo_types = t.get_cargo_types()
        if cargo_type not in cargo_types and "general" not in cargo_types:
            continue

        path = t.get_path_nodes()
        modes_list = t.get_mode_sequence()
        if len(path) < 2 or len(modes_list) != len(path) - 1:
            continue

        route = _build_route(dict(graph), nodes_map, modes_map, path, modes_list,
                             origin_city, dest_city, weight_ton,
                             template=t)
        if route:
            results.append(route)

    # 如果模板数量不足，用 Dijkstra 补充
    if len(results) < 3:
        graph_dict, nodes, modes = load_graph_from_db(db)
        extra = find_routes(graph_dict, nodes, modes, origin_city, dest_city,
                            cargo_type, weight_ton, k=5)
        existing_keys = {r["id"] for r in results}
        for r in extra:
            if r["id"] not in existing_keys:
                results.append(r)

    results.sort(key=lambda r: r["total_cost_per_ton"])
    if results:
        _apply_labels(results)

    return results[:10]


def _enumerate_mode_combos(graph: Dict, path: List[int], max_transship: int) -> List[List[str]]:
    """为给定节点路径枚举所有可行的运输方式组合"""
    from itertools import product

    all_options = []
    for i in range(len(path) - 1):
        key = (path[i], path[i + 1])
        arcs = graph.get(key, [])
        if not arcs:
            return []
        modes_here = [a.transport_mode for a in arcs]
        all_options.append(modes_here)

    # 生成所有组合并过滤换装次数
    valid = []
    for combo in product(*all_options):
        transship_count = sum(1 for j in range(len(combo) - 1) if combo[j] != combo[j + 1])
        if transship_count <= max_transship:
            valid.append(list(combo))

    return valid[:20]  # 限制组合数避免爆炸


def _build_route(graph: Dict, nodes: Dict, modes: Dict,
                 path: List[int], mode_seq: List[str],
                 origin_city: str, dest_city: str, weight_ton: float,
                 template=None) -> Optional[Dict]:
    """构建单条路径方案的详细信息"""
    if len(path) != len(mode_seq) + 1:
        return None

    segments = []
    total_transport_cost = 0
    total_transship_cost = 0
    total_time = 0
    total_distance = 0
    total_carbon = 0
    transship_count = 0

    for i in range(len(mode_seq)):
        from_id = path[i]
        to_id = path[i + 1]
        mode = mode_seq[i]
        key = (from_id, to_id)

        arcs = graph.get(key, [])
        arc = next((a for a in arcs if a.transport_mode == mode), None)
        if not arc:
            return None

        from_node = nodes.get(from_id)
        to_node = nodes.get(to_id)
        if not from_node or not to_node:
            continue

        seg_cost = arc.cost_per_ton * weight_ton
        total_transport_cost += seg_cost
        total_time += arc.transit_time_h
        total_distance += arc.distance_km
        total_carbon += arc.carbon_factor * arc.distance_km * weight_ton / 1000

        segments.append({
            "from_node_id": from_id,
            "from_node_name": from_node.name,
            "to_node_id": to_id,
            "to_node_name": to_node.name,
            "transport_mode": mode,
            "mode_label": MODE_LABEL.get(mode, mode),
            "distance_km": arc.distance_km,
            "transit_time_h": arc.transit_time_h,
            "cost_per_ton": arc.cost_per_ton,
            "carbon_kg": round(arc.carbon_factor * arc.distance_km * weight_ton / 1000, 2),
        })

        # 换装检测
        if i < len(mode_seq) - 1 and mode_seq[i] != mode_seq[i + 1]:
            node = nodes.get(to_id)
            if node:
                ts_cost, ts_time = _get_transship_cost_time(node, mode, mode_seq[i + 1])
                total_transship_cost += ts_cost * (weight_ton / 20)
                total_time += ts_time
                transship_count += 1

    total_cost = total_transport_cost + total_transship_cost

    # 构建结果
    path_names = [nodes[nid].name if nid in nodes else f"节点{nid}" for nid in path]

    route_id_parts = [str(nid) for nid in path] + mode_seq
    route_id = "-".join(route_id_parts)

    result = {
        "id": route_id,
        "name": f"{path_names[0]} → {path_names[-1]}",
        "origin_city": origin_city,
        "dest_city": dest_city,
        "path_nodes": path,
        "path_names": path_names,
        "mode_sequence": mode_seq,
        "mode_labels": [MODE_LABEL.get(m, m) for m in mode_seq],
        "mode_icons": [MODE_ICON.get(m, "🚛") for m in mode_seq],
        "segments": segments,
        "total_cost_per_ton": round(total_cost / weight_ton, 2) if weight_ton > 0 else 0,
        "total_time_h": round(total_time, 1),
        "total_distance_km": round(total_distance, 1),
        "total_carbon_kg": round(total_carbon, 1),
        "transship_count": transship_count,
        "transport_cost": round(total_transport_cost, 2),
        "transship_cost": round(total_transship_cost, 2),
        "total_cost": round(total_cost, 2),
        "labels": [],
        "schedule_note": template.schedule_note if template else "",
        "is_template": template is not None,
    }
    return result


def _get_transship_cost_time(node, from_mode: str, to_mode: str) -> Tuple[float, float]:
    """获取换装费用和时间"""
    pair = tuple(sorted([from_mode, to_mode]))
    if pair == ("rail", "waterway"):
        return (node.transship_cost_rw or 0, node.transship_time_rw or 0)
    elif pair == ("rail", "road"):
        return (node.transship_cost_rr or 0, node.transship_time_rr or 0)
    elif pair == ("road", "waterway"):
        return (node.transship_cost_ww or 0, node.transship_time_ww or 0)
    return (0, 0)


def _apply_labels(results: List[Dict]):
    """为结果列表打上标签"""
    if not results:
        return
    cheapest = min(results, key=lambda r: r["total_cost_per_ton"])
    fastest = min(results, key=lambda r: r["total_time_h"])
    fewest_transship = min(results, key=lambda r: r["transship_count"])

    for r in results:
        labels = []
        if r["id"] == cheapest["id"]:
            labels.append("💰 最经济")
        if r["id"] == fastest["id"]:
            labels.append("⏱️ 最快")
        if r["id"] == fewest_transship["id"]:
            labels.append("🛡️ 最稳妥")
        r["labels"] = labels


def _deduplicate_results(results: List[Dict]) -> List[Dict]:
    """去重：相同路径+模式组合只保留最优的"""
    seen = {}
    for r in results:
        key = (tuple(r["path_nodes"]), tuple(r["mode_sequence"]))
        if key not in seen or r["total_cost_per_ton"] < seen[key].total_cost_per_ton:
            seen[key] = r
    return list(seen.values())
