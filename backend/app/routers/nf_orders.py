"""有色金属路径优化 — 订单管理 API (NF)"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
import random

from app.database import get_db
from app.models.order import Order
from app.schemas.order import OrderCreate, OrderUpdate, OrderResponse

router = APIRouter()


def _generate_nf_order_no() -> str:
    now = datetime.now()
    return f"NF{now.strftime('%Y%m%d%H%M')}{random.randint(1000, 9999)}"


@router.get("/nf/orders", response_model=list[OrderResponse], summary="NF订单列表")
def list_nf_orders(
    status: Optional[str] = Query(None),
    keyword: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(Order)
    if status: query = query.filter(Order.status == status)
    if keyword:
        query = query.filter(
            (Order.order_no.ilike(f"%{keyword}%")) |
            (Order.cargo_name.ilike(f"%{keyword}%"))
        )
    query = query.order_by(Order.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    return query.all()


@router.post("/nf/orders", response_model=OrderResponse, summary="创建NF订单")
def create_nf_order(body: OrderCreate, db: Session = Depends(get_db)):
    order = Order(
        order_no=_generate_nf_order_no(),
        cargo_name=body.cargo_name,
        cargo_category_id=body.cargo_category_id,
        weight_ton=body.weight_ton,
        volume_teu=body.volume_teu,
        value_per_ton=body.value_per_ton,
        origin_node_id=body.origin_node_id,
        destination_node_id=body.destination_node_id,
        time_window_h=body.time_window_h,
        is_urgent=body.is_urgent,
        status="pending",
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


@router.get("/nf/orders/pool", summary="NF订单池")
def nf_order_pool(db: Session = Depends(get_db)):
    return db.query(Order).filter(Order.status == "pending").all()


@router.get("/nf/orders/{order_id}", response_model=OrderResponse, summary="NF订单详情")
def get_nf_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order: raise HTTPException(404, "订单不存在")
    return order


@router.put("/nf/orders/{order_id}", response_model=OrderResponse, summary="更新NF订单")
def update_nf_order(order_id: int, body: OrderUpdate, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order: raise HTTPException(404, "订单不存在")
    update_data = body.model_dump(exclude_unset=True)
    for k, v in update_data.items(): setattr(order, k, v)
    db.commit()
    db.refresh(order)
    return order


@router.delete("/nf/orders/{order_id}", summary="删除NF订单")
def delete_nf_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order: raise HTTPException(404, "订单不存在")
    db.delete(order)
    db.commit()
    return {"message": "已删除", "order_id": order_id}
