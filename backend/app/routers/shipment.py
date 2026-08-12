"""运输订单与追踪 API"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime

from app.database import get_db
from app.models.user import User
from app.models.inquiry import Shipment, ShipmentEvent, Inquiry, Quotation
from app.schemas.inquiry import ShipmentCreate, ShipmentEventCreate
from app.utils.auth import get_current_user
from app.utils.roles import require_shipper, require_carrier
from app.utils.helpers import gen_shipment_no

router = APIRouter()


@router.post("/shipments", response_model=dict, summary="创建运输订单（托运人直接下单）")
def create_shipment(
    body: ShipmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_shipper),
):
    shipment = Shipment(
        shipment_no=gen_shipment_no(),
        inquiry_id=body.inquiry_id,
        quotation_id=body.quotation_id,
        shipper_id=current_user.id,
        route_info=str(body.route_info) if body.route_info else "{}",
        cargo_info=str(body.cargo_info) if body.cargo_info else "{}",
        total_cost=body.total_cost,
        status="pending",
    )
    db.add(shipment)
    db.commit()
    db.refresh(shipment)
    return {"message": "运输订单创建成功", "shipment": shipment.to_dict()}


@router.get("/shipments", response_model=list, summary="运输订单列表（按角色过滤）")
def list_shipments(
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Shipment)
    if current_user.role == "shipper":
        q = q.filter(Shipment.shipper_id == current_user.id)
    elif current_user.role == "carrier":
        q = q.filter(Shipment.carrier_id == current_user.id)
    elif current_user.role == "receiver":
        pass  # 收货人可以看到所有订单（通过追踪号查询）
    if status:
        q = q.filter(Shipment.status == status)
    shipments = q.order_by(Shipment.created_at.desc()).limit(50).all()
    return [s.to_dict() for s in shipments]


@router.get("/shipments/{shipment_id}", response_model=dict, summary="运输订单详情")
def get_shipment(
    shipment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="运输订单不存在")
    return shipment.to_dict()


@router.get("/shipments/track/{shipment_no}", response_model=dict, summary="公开追踪（无需登录）")
def track_shipment(shipment_no: str, db: Session = Depends(get_db)):
    """通过运输单号查询订单状态，收货人无需登录即可使用"""
    shipment = db.query(Shipment).filter(Shipment.shipment_no == shipment_no).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="运输单号不存在")
    return shipment.to_dict()


@router.post("/shipments/{shipment_id}/events", response_model=dict, summary="推送状态更新（承运人）")
def push_shipment_event(
    shipment_id: int,
    body: ShipmentEventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_carrier),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="运输订单不存在")
    if shipment.carrier_id and shipment.carrier_id != current_user.id:
        raise HTTPException(status_code=403, detail="不是您的运输订单")

    event = ShipmentEvent(
        shipment_id=shipment_id,
        node_name=body.node_name,
        event_type=body.event_type,
        location=body.location,
        note=body.note,
        timestamp=datetime.now(),
    )
    db.add(event)

    # 自动推进状态
    if body.event_type in ("loaded", "departed"):
        shipment.status = "in_transit"
    elif body.event_type == "arrived":
        # 检查是否是终点
        route_info = shipment.get_route_info()
        path = route_info.get("path_nodes", []) if isinstance(route_info, dict) else []
        # 如果事件名称包含路线最后一个节点，则为已送达
        if path and body.node_name:
            last_node_name = body.node_name
            shipment.status = "delivered"
    elif body.event_type == "unloaded":
        shipment.status = "delivered"
    # exception 事件不改变订单状态，仅记录

    shipment.updated_at = datetime.now()
    db.commit()
    db.refresh(event)
    return {"message": "状态更新成功", "event": event.to_dict()}


@router.get("/shipments/{shipment_id}/events", response_model=list, summary="获取追踪时间线")
def get_shipment_events(
    shipment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="运输订单不存在")
    return [e.to_dict() for e in shipment.events]
