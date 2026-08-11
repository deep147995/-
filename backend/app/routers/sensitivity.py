"""敏感性分析 API"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import json

from app.database import get_db
from app.models.order import Order
from app.models.network import Node, Arc
from app.models.transport import TransportMode
from app.models.monitoring import SensitivityAnalysis
from app.schemas.sensitivity import SensitivityRequest, SensitivityResponse
from app.engine.sensitivity import SensitivityAnalyzer

router = APIRouter()


@router.post("/sensitivity/analyze")
def run_sensitivity_analysis(req: SensitivityRequest, db: Session = Depends(get_db)):
    """执行敏感性分析"""
    order = db.query(Order).filter(Order.id == req.order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")

    # 加载网络数据
    nodes = {n.id: n for n in db.query(Node).all()}
    arcs = list(db.query(Arc).filter(Arc.is_active == True).all())
    modes = {m.mode_code: m for m in db.query(TransportMode).all()}

    graph = {}
    for arc in arcs:
        key = (arc.from_node_id, arc.to_node_id)
        if key not in graph:
            graph[key] = []
        graph[key].append(arc)

    base_params = {
        "origin_node_id": order.origin_node_id,
        "destination_node_id": order.destination_node_id,
        "weight_ton": order.weight_ton,
        "value_per_ton": order.value_per_ton,
        "time_window_h": order.time_window_h,
    }

    ga_config = req.ga_params or {
        "pop_size": 60, "max_generations": 80,
    }

    analyzer = SensitivityAnalyzer(graph, nodes, modes, base_params, ga_config)
    result = analyzer.sweep(req.param_name, req.param_range, req.steps)

    # 保存到数据库
    analysis = SensitivityAnalysis(
        order_id=req.order_id,
        param_name=req.param_name,
        param_values=json.dumps(result["param_values"]),
        optimal_costs=json.dumps(result["optimal_costs"]),
        optimal_times=json.dumps(result["optimal_times"]),
        route_switches=json.dumps(result["switch_points"]),
    )
    db.add(analysis)
    db.commit()

    return result


@router.get("/sensitivity/history/{order_id}")
def get_sensitivity_history(order_id: int, db: Session = Depends(get_db)):
    """获取订单的历史敏感性分析记录"""
    records = db.query(SensitivityAnalysis).filter(
        SensitivityAnalysis.order_id == order_id
    ).order_by(SensitivityAnalysis.created_at.desc()).all()
    return [r.to_dict() for r in records]
