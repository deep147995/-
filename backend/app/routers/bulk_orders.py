"""大宗货物换装优化 — 订单管理 API (Bulk)"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
import random

from app.database import get_db
from app.models.bulk import BulkOrder
from app.schemas.bulk import BulkOrderCreate, BulkOrderResponse

router = APIRouter()


def _generate_bulk_order_no() -> str:
    now = datetime.now()
    return f"BK{now.strftime('%Y%m%d%H%M')}{random.randint(1000, 9999)}"


@router.get("/bulk/orders", response_model=list[BulkOrderResponse], summary="大宗订单列表")
def list_bulk_orders(
    status: Optional[str] = Query(None),
    keyword: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(BulkOrder)
    if status: query = query.filter(BulkOrder.status == status)
    if keyword:
        query = query.filter(
            (BulkOrder.order_no.ilike(f"%{keyword}%")) |
            (BulkOrder.cargo_name.ilike(f"%{keyword}%"))
        )
    query = query.order_by(BulkOrder.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    return query.all()


@router.post("/bulk/orders", response_model=BulkOrderResponse, summary="创建大宗订单")
def create_bulk_order(body: BulkOrderCreate, db: Session = Depends(get_db)):
    order = BulkOrder(
        order_no=_generate_bulk_order_no(),
        cargo_name=body.cargo_name,
        cargo_category_id=body.cargo_category_id,
        commodity_type=body.commodity_type,
        weight_ton=body.weight_ton,
        volume_teu=body.volume_teu,
        batch_size_ton=body.batch_size_ton,
        value_per_ton=body.value_per_ton,
        origin_node_id=body.origin_node_id,
        destination_node_id=body.destination_node_id,
        transship_limit=body.transship_limit,
        time_window_h=body.time_window_h,
        status="pending",
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


@router.get("/bulk/orders/pool", summary="大宗订单池")
def bulk_order_pool(db: Session = Depends(get_db)):
    return db.query(BulkOrder).filter(BulkOrder.status == "pending").all()


@router.get("/bulk/orders/{order_id}", response_model=BulkOrderResponse, summary="大宗订单详情")
def get_bulk_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(BulkOrder).filter(BulkOrder.id == order_id).first()
    if not order: raise HTTPException(404, "订单不存在")
    return order


@router.put("/bulk/orders/{order_id}", response_model=BulkOrderResponse, summary="更新大宗订单")
def update_bulk_order(order_id: int, body: BulkOrderCreate, db: Session = Depends(get_db)):
    order = db.query(BulkOrder).filter(BulkOrder.id == order_id).first()
    if not order: raise HTTPException(404, "订单不存在")
    update_data = body.model_dump(exclude_unset=True)
    for k, v in update_data.items(): setattr(order, k, v)
    db.commit()
    db.refresh(order)
    return order


@router.delete("/bulk/orders/{order_id}", summary="删除大宗订单")
def delete_bulk_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(BulkOrder).filter(BulkOrder.id == order_id).first()
    if not order: raise HTTPException(404, "订单不存在")
    db.delete(order)
    db.commit()
    return {"message": "已删除", "order_id": order_id}
