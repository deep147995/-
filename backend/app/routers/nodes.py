"""换装节点监控 API"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
import random

from app.database import get_db
from app.models.network import Node
from app.models.monitoring import CapacitySnapshot

router = APIRouter()


@router.get("/nodes")
def list_nodes(
    city: Optional[str] = Query(None),
    node_type: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """节点列表（含饱和度、排队时间）"""
    query = db.query(Node)
    if city:
        query = query.filter(Node.city == city)
    if node_type:
        query = query.filter(Node.node_type == node_type)
    if status:
        query = query.filter(Node.status == status)

    nodes = query.filter(Node.is_active == True).all()
    result = []
    for node in nodes:
        data = node.to_dict()
        # 附加运力快照
        snapshots = db.query(CapacitySnapshot).filter(
            CapacitySnapshot.node_id == node.id
        ).all()
        data["capacity"] = {
            "road": {"used": 0, "total": node.capacity_road},
            "rail": {"used": 0, "total": node.capacity_rail},
            "waterway": {"used": 0, "total": node.capacity_water},
        }
        for snap in snapshots:
            if snap.mode in data["capacity"]:
                data["capacity"][snap.mode] = {
                    "used": snap.used_capacity,
                    "total": snap.total_capacity,
                    "utilization_pct": round(snap.used_capacity / snap.total_capacity * 100, 1) if snap.total_capacity > 0 else 0,
                }
        # 计算综合饱和度
        total_used = sum(s.used_capacity for s in snapshots)
        total_cap = sum(s.total_capacity for s in snapshots)
        data["overall_utilization_pct"] = round(total_used / total_cap * 100, 1) if total_cap > 0 else 0
        result.append(data)

    return result


@router.get("/nodes/bottlenecks")
def get_bottlenecks(db: Session = Depends(get_db)):
    """瓶颈节点列表（饱和度>80%或排队>2h）"""
    nodes = db.query(Node).filter(Node.is_active == True).all()
    bottlenecks = []
    for node in nodes:
        snaps = db.query(CapacitySnapshot).filter(CapacitySnapshot.node_id == node.id).all()
        for snap in snaps:
            if snap.total_capacity > 0:
                util = snap.used_capacity / snap.total_capacity
                if util > 0.8 or node.current_queue_h > 2:
                    bottlenecks.append({
                        "node_id": node.id,
                        "node_name": node.name,
                        "mode": snap.mode,
                        "utilization_pct": round(util * 100, 1),
                        "queue_h": node.current_queue_h,
                        "severity": "critical" if util > 0.9 else "warning",
                    })
    return bottlenecks


@router.get("/nodes/{node_id}")
def get_node_detail(node_id: int, db: Session = Depends(get_db)):
    """节点详情"""
    node = db.query(Node).filter(Node.id == node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="节点不存在")

    data = node.to_dict()
    snaps = db.query(CapacitySnapshot).filter(CapacitySnapshot.node_id == node_id).all()
    data["capacity_snapshots"] = [s.to_dict() for s in snaps]

    # 历史趋势（模拟）
    data["history"] = _generate_mock_history(node)
    return data


@router.post("/nodes/{node_id}/queue")
def update_queue(node_id: int, queue_h: float, db: Session = Depends(get_db)):
    """更新节点排队时间（模拟数据注入）"""
    node = db.query(Node).filter(Node.id == node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="节点不存在")
    node.current_queue_h = queue_h
    node.status = "normal" if queue_h < 1 else ("busy" if queue_h < 3 else "congested")
    db.commit()
    return node.to_dict()


@router.get("/nodes/{node_id}/alternatives")
def get_alternatives(node_id: int, db: Session = Depends(get_db)):
    """获取拥堵节点的替代节点建议"""
    node = db.query(Node).filter(Node.id == node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="节点不存在")

    # 找同城市或邻近城市的同类型节点
    alternatives = db.query(Node).filter(
        Node.id != node_id,
        Node.is_active == True,
        Node.status != "congested",
        Node.node_type == node.node_type,
    ).all()

    # 按距离排序（简化：同城市的排前面）
    same_city = [n for n in alternatives if n.city == node.city]
    other_city = [n for n in alternatives if n.city != node.city]

    result = []
    for n in same_city + other_city[:5]:
        result.append({
            "id": n.id, "code": n.code, "name": n.name,
            "city": n.city, "status": n.status,
            "queue_h": n.current_queue_h,
            "is_same_city": n.city == node.city,
        })

    return result[:8]


def _generate_mock_history(node: Node) -> list:
    """生成模拟的历史趋势数据"""
    base_queue = node.current_queue_h or random.uniform(0.5, 2.0)
    history = []
    for i in range(24):
        hour = (8 + i) % 24
        # 模拟日间高峰、夜间低谷
        if 8 <= hour <= 18:
            factor = 1.0 + random.uniform(-0.1, 0.6)
        else:
            factor = 0.3 + random.uniform(-0.1, 0.3)
        history.append({
            "hour": hour,
            "queue_h": round(base_queue * factor, 2),
            "throughput": round(random.uniform(50, 200) * factor, 1),
        })
    return sorted(history, key=lambda h: h["hour"])
