"""运力看板 + 首页统计 API"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.network import Node, Arc
from app.models.inquiry import Inquiry, Shipment
from app.models.route_template import RouteTemplate

router = APIRouter()


@router.get("/dashboard/capacity")
def get_capacity_dashboard(db: Session = Depends(get_db)):
    """运力看板数据"""
    nodes = db.query(Node).filter(Node.is_active == True).all()

    by_mode = {
        "road": {"total_capacity": 0, "node_count": 0},
        "rail": {"total_capacity": 0, "node_count": 0},
        "waterway": {"total_capacity": 0, "node_count": 0},
    }
    by_node = []

    for node in nodes:
        if node.capacity_road > 0:
            by_mode["road"]["total_capacity"] += node.capacity_road
            by_mode["road"]["node_count"] += 1
        if node.capacity_rail > 0:
            by_mode["rail"]["total_capacity"] += node.capacity_rail
            by_mode["rail"]["node_count"] += 1
        if node.capacity_water > 0:
            by_mode["waterway"]["total_capacity"] += node.capacity_water
            by_mode["waterway"]["node_count"] += 1

        total_cap = node.capacity_road + node.capacity_rail + node.capacity_water
        by_node.append({
            "node_id": node.id,
            "node_name": node.name,
            "city": node.city,
            "node_type": node.node_type,
            "total_capacity": total_cap,
            "queue_h": node.current_queue_h or 0,
            "status": node.status or "normal",
        })

    return {
        "by_mode": by_mode,
        "by_node": sorted(by_node, key=lambda x: x["total_capacity"], reverse=True),
        "summary": {
            "total_nodes": len(nodes),
            "active_arcs": db.query(Arc).filter(Arc.is_active == True).count(),
        },
    }


@router.get("/dashboard/statistics")
def get_statistics(db: Session = Depends(get_db)):
    """平台统计数据"""
    total_inquiries = db.query(Inquiry).count()
    open_inquiries = db.query(Inquiry).filter(Inquiry.status == "open").count()
    total_shipments = db.query(Shipment).count()
    in_transit_shipments = db.query(Shipment).filter(Shipment.status == "in_transit").count()
    delivered_shipments = db.query(Shipment).filter(Shipment.status == "delivered").count()
    total_templates = db.query(RouteTemplate).filter(RouteTemplate.is_active == 1).count()

    return {
        "total_inquiries": total_inquiries,
        "open_inquiries": open_inquiries,
        "total_shipments": total_shipments,
        "in_transit_shipments": in_transit_shipments,
        "delivered_shipments": delivered_shipments,
        "total_route_templates": total_templates,
        "active_nodes": db.query(Node).filter(Node.is_active == True).count(),
        "active_arcs": db.query(Arc).filter(Arc.is_active == True).count(),
    }
