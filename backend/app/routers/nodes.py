"""换装节点查询 API"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.models.network import Node

router = APIRouter()


@router.get("/nodes")
def list_nodes(
    city: Optional[str] = Query(None),
    node_type: Optional[str] = Query(None),
    business_status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """节点列表（含运力信息）"""
    query = db.query(Node)
    if city:
        query = query.filter(Node.city == city)
    if node_type:
        query = query.filter(Node.node_type == node_type)

    nodes = query.filter(Node.is_active == True).all()
    result = []
    for node in nodes:
        data = node.to_dict()
        data["capacity"] = {
            "road": {"total": node.capacity_road},
            "rail": {"total": node.capacity_rail},
            "waterway": {"total": node.capacity_water},
        }
        # 综合运力
        total_cap = node.capacity_road + node.capacity_rail + node.capacity_water
        data["total_capacity"] = total_cap
        result.append(data)

    return result


@router.get("/nodes/bottlenecks")
def get_bottlenecks(db: Session = Depends(get_db)):
    """瓶颈节点列表（排队>2h）"""
    nodes = db.query(Node).filter(Node.is_active == True).all()
    bottlenecks = []
    for node in nodes:
        if node.current_queue_h > 2:
            bottlenecks.append({
                "node_id": node.id,
                "node_name": node.name,
                "city": node.city,
                "queue_h": node.current_queue_h,
                "severity": "critical" if node.current_queue_h > 4 else "warning",
            })
    return bottlenecks


@router.get("/nodes/{node_id}")
def get_node_detail(node_id: int, db: Session = Depends(get_db)):
    """节点详情"""
    node = db.query(Node).filter(Node.id == node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="节点不存在")

    data = node.to_dict()
    data["capacity"] = {
        "road": node.capacity_road,
        "rail": node.capacity_rail,
        "waterway": node.capacity_water,
    }
    data["transship"] = {
        "rw": {"time_h": node.transship_time_rw, "cost": node.transship_cost_rw},
        "rr": {"time_h": node.transship_time_rr, "cost": node.transship_cost_rr},
        "ww": {"time_h": node.transship_time_ww, "cost": node.transship_cost_ww},
    }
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
