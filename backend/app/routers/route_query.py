"""路径查询 API — 多式联运路径智能搜索"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.schemas.route import RouteSearchRequest
from app.engine.route_finder import load_graph_from_db, find_routes, find_routes_from_templates

router = APIRouter()


@router.post("/routes/search", response_model=list, summary="搜索多式联运路径")
def search_routes(body: RouteSearchRequest, db: Session = Depends(get_db)):
    """
    查询从起点城市到终点城市的所有可行多式联运路径。
    优先匹配预置模板，不足时使用 Dijkstra KSP 算法补充。

    返回卡片式方案列表，含费用、时间、换装次数和标签。
    """
    # 优先使用模板 + Dijkstra 混合方案
    results = find_routes_from_templates(
        db,
        origin_city=body.origin_city,
        dest_city=body.dest_city,
        cargo_type=body.cargo_type,
        weight_ton=body.weight_ton,
    )

    # 如果混合查询结果不足，直接用 Dijkstra
    if len(results) < 2:
        graph, nodes, modes = load_graph_from_db(db)
        results = find_routes(
            graph, nodes, modes,
            origin_city=body.origin_city,
            dest_city=body.dest_city,
            cargo_type=body.cargo_type,
            weight_ton=body.weight_ton,
            max_transship=body.max_transship,
        )

    return results


@router.get("/routes/detail", response_model=dict, summary="路径详情")
def route_detail(
    route_id: str = Query(..., description="路径ID"),
    origin_city: str = Query("郴州市"),
    dest_city: str = Query("上海市"),
    cargo_type: str = Query("general"),
    weight_ton: float = Query(100),
    db: Session = Depends(get_db),
):
    """
    获取指定路径的详细信息：费用拆解、时间线、班期参考。
    route_id 格式：nodeId-nodeId-...-mode-mode-...
    """
    graph, nodes, modes = load_graph_from_db(db)

    # 解析 route_id
    parts = route_id.split("-")
    # 找到模式和节点的分界点
    mode_start = -1
    for i, p in enumerate(parts):
        if p in ("road", "rail", "waterway"):
            mode_start = i
            break

    if mode_start < 0:
        raise HTTPException(status_code=400, detail="无效的路径ID格式")

    node_strs = parts[:mode_start]
    mode_strs = parts[mode_start:]

    path = [int(n) for n in node_strs]

    from app.engine.route_finder import _build_route
    route = _build_route(graph, nodes, modes, path, mode_strs,
                         origin_city, dest_city, weight_ton)
    if not route:
        raise HTTPException(status_code=404, detail="路径未找到")

    # 费用拆解表
    cost_breakdown = []
    for seg in route["segments"]:
        cost_breakdown.append({
            "segment": f'{seg["from_node_name"]} → {seg["to_node_name"]}',
            "mode": seg["mode_label"],
            "distance": f'{seg["distance_km"]} km',
            "time": f'{seg["transit_time_h"]} h',
            "cost": f'¥{seg["cost_per_ton"]}/吨',
            "carbon": f'{seg["carbon_kg"]} kg',
        })

    # 时间线
    timeline = []
    accumulated_time = 0.0
    for i, seg in enumerate(route["segments"]):
        timeline.append({
            "step": i + 1,
            "node": seg["from_node_name"],
            "action": "发运" if i == 0 else ("换装" if i > 0 and (i < len(route["segments"]) and route["mode_sequence"][i] != route["mode_sequence"][i-1] if i > 0 and i < len(route["mode_sequence"]) else True) else "到达"),
            "time": f"+{accumulated_time:.1f}h",
            "mode": seg["mode_label"],
        })
        accumulated_time += seg["transit_time_h"]
    timeline.append({
        "step": len(route["segments"]) + 1,
        "node": route["segments"][-1]["to_node_name"] if route["segments"] else "终点",
        "action": "到达目的地",
        "time": f"+{accumulated_time:.1f}h",
        "mode": "—",
    })

    # 班期参考
    schedule_refs = []
    if route.get("schedule_note"):
        schedule_refs = route["schedule_note"].split("，")
    else:
        # 从路径中的水运节点生成班期提示
        for seg in route["segments"]:
            if seg["transport_mode"] == "waterway":
                schedule_refs.append(f"{seg['from_node_name']}：每日/隔日发船")
                break
        for seg in route["segments"]:
            if seg["transport_mode"] == "rail":
                schedule_refs.append(f"{seg['from_node_name']}：每日发车")
                break

    return {
        "route": route,
        "cost_breakdown_table": cost_breakdown,
        "timeline": timeline,
        "schedule_reference": schedule_refs,
    }

