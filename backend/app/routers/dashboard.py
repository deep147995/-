"""运力看板 + 首页统计 API"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.network import Node, Arc
from app.models.order import Order, OptimizationResult
from app.models.monitoring import CapacitySnapshot
from app.models.waybill import Waybill

router = APIRouter()


@router.get("/dashboard/capacity")
def get_capacity_dashboard(db: Session = Depends(get_db)):
    """运力看板数据"""
    snapshots = db.query(CapacitySnapshot).all()

    by_mode = {"road": {"used": 0, "total": 0}, "rail": {"used": 0, "total": 0}, "waterway": {"used": 0, "total": 0}}
    by_node = []

    for snap in snapshots:
        if snap.mode in by_mode:
            by_mode[snap.mode]["used"] += snap.used_capacity
            by_mode[snap.mode]["total"] += snap.total_capacity

    # 各节点运力利用率
    nodes = db.query(Node).filter(Node.is_active == True).all()
    for node in nodes:
        node_snaps = [s for s in snapshots if s.node_id == node.id]
        total_used = sum(s.used_capacity for s in node_snaps)
        total_cap = sum(s.total_capacity for s in node_snaps)
        by_node.append({
            "node_id": node.id,
            "node_name": node.name,
            "utilization_pct": round(total_used / total_cap * 100, 1) if total_cap > 0 else 0,
            "status": node.status,
        })

    return {
        "by_mode": {k: {**v, "utilization_pct": round(v["used"] / v["total"] * 100, 1) if v["total"] > 0 else 0}
                     for k, v in by_mode.items()},
        "by_node": sorted(by_node, key=lambda x: x["utilization_pct"], reverse=True),
    }


@router.get("/dashboard/statistics")
def get_statistics(db: Session = Depends(get_db)):
    """平台统计数据"""
    total_orders = db.query(Order).count()
    optimized_orders = db.query(Order).filter(Order.status == "optimized").count()
    total_results = db.query(OptimizationResult).count()
    total_waybills = db.query(Waybill).count()
    total_carbon_saved = db.query(OptimizationResult).filter(
        OptimizationResult.scheme_rank == 1
    ).all()

    avg_carbon_saved = 0
    if total_carbon_saved:
        # 粗略估算（对比纯公路）
        avg_carbon_saved = sum(
            r.total_distance_km * 100 * 0.062 - r.total_carbon_kg
            for r in total_carbon_saved if r.total_distance_km > 0
        ) / len(total_carbon_saved)

    # 总成本节省
    results = db.query(OptimizationResult).filter(OptimizationResult.scheme_rank == 1).all()
    total_saved = 0
    for r in results:
        # 估算纯公路成本作为对比基线
        road_cost = r.total_distance_km * 0.85 * 100  # 按公路运价×距离×100吨
        total_saved += max(0, road_cost - r.total_cost)

    return {
        "total_orders": total_orders,
        "optimized_orders": optimized_orders,
        "optimization_rate": round(optimized_orders / total_orders * 100, 1) if total_orders > 0 else 0,
        "total_results": total_results,
        "total_waybills": total_waybills,
        "avg_carbon_saved_kg": round(avg_carbon_saved, 2),
        "total_cost_saved_yuan": round(total_saved, 2),
        "active_nodes": db.query(Node).filter(Node.is_active == True).count(),
        "active_arcs": db.query(Arc).filter(Arc.is_active == True).count(),
    }
